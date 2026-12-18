"""
Replacement for WhoDisPokemon/audio.py
Uses ffmpeg-python instead of moviepy to avoid:
  - subprocess terminal windows on Windows
  - unnecessary video re-encoding (stream copy wherever possible)
  - the heavyweight moviepy import chain

Requires: pip install ffmpeg-python
ffmpeg binary must be on PATH (same requirement as moviepy had).
"""

import os
import subprocess
import sys

import ffmpeg
from pydub import AudioSegment

AudioSegment.converter = "ffmpeg"
AudioSegment.ffmpeg = "ffmpeg"

import pydub.utils
_orig_popen = pydub.utils.Popen
def _silent_popen(*args, **kwargs):
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return _orig_popen(*args, **kwargs)
pydub.utils.Popen = _silent_popen

HERE = os.path.abspath(os.path.dirname(__file__))

WTP_ANSWER      = os.path.join(HERE, "WTP_answer.wav")
OUTPUT          = os.path.join(HERE, "output")
TEMP_PATH       = os.path.join(HERE, "WTP_TEMP.wav")
WTP_ANSWER_VID  = os.path.join(HERE, "WTP_answer.mp4")
WTP_START       = os.path.join(HERE, "WTP_start.wav")
WTP_START_VID   = os.path.join(HERE, "WTP_start.mp4")
WTP_QUESTION    = os.path.join(HERE, "WTP_question.wav")
WTP_QUESTION_VID        = os.path.join(HERE, "WTP_question.mp4")
WTP_QUESTION_VIDEO_AUDIO = os.path.join(HERE, "WTP_question_complete.mp4")
WTP_QUESTION_FULL       = os.path.join(HERE, "WTP_question_complete_full.mp4")
WTP_START_VIDEO_AUDIO   = os.path.join(HERE, "WTP_start_complete.mp4")
WTP_ANSWER_NAME         = os.path.join(HERE, "WTP_answer_name.wav")
WTP_ANSWER_NAME_VIDEO   = os.path.join(HERE, "WTP_answer_name_video.mp4")
WTPIKACHU       = os.path.join(HERE, "WTPIKACHU.wav")


# Suppress the ffmpeg console window on Windows
# _FFMPEG_KWARGS = {}
# if sys.platform == "win32":
#     _FFMPEG_KWARGS["creationflags"] = subprocess.CREATE_NO_WINDOW


# def _run(stream):
#     args = stream.compile()
#     kwargs = {}
#     if sys.platform == "win32":
#         kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
#     subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs)


def _run(stream):
    args = ffmpeg.compile(stream, overwrite_output=True)
    print("change applied")
    result = subprocess.run(args, creationflags=subprocess.CREATE_NO_WINDOW)
    print(result.returncode)
    print("AAAND DONE")

def add_name_to_video(bg_path, pokename_path, export_path):
    """Overlay TTS mp3 at 1500 ms into the background wav. Pure pydub, unchanged."""
    background = AudioSegment.from_file(bg_path, format="wav")
    pokename   = AudioSegment.from_file(pokename_path, format="mp3")
    overlay    = background.overlay(pokename, position=1500)
    overlay.export(export_path, format="wav")


def combine_audio_and_video(video_path, audio_path, export_path):
    """
    Mux a wav audio file into a video.
    Video stream is copied without re-encoding (-c:v copy).
    Audio is encoded to aac for mp4 compatibility.
    """
    video = ffmpeg.input(video_path)
    audio = ffmpeg.input(audio_path)
    _run(
        ffmpeg.output(
            video.video, audio.audio,
            export_path,
            vcodec="libx264",    
            acodec="aac",
            # shortest=None,      # trim to shortest stream (matches moviepy .subclip behaviour)
        ).overwrite_output()
    )


def combine_start_and_question(export_path):
    """Concatenate start and question clips. Video copied, audio re-encoded once."""
    # Write a concat list file — simpler and faster than the filter_complex approach
    list_path = os.path.join(HERE, "_concat_list.txt")
    with open(list_path, "w") as f:
        f.write(f"file '{WTP_START_VIDEO_AUDIO}'\n")
        f.write(f"file '{WTP_QUESTION_VIDEO_AUDIO}'\n")

    _run(
        ffmpeg.input(list_path, format="concat", safe=0)
              .output(export_path, vcodec="libx264", acodec="aac")
              .overwrite_output()
    )
    os.remove(list_path)


def create_answer_video(bg_path, pokename_path, video_path, export_path):
    add_name_to_video(bg_path, pokename_path, TEMP_PATH)
    combine_audio_and_video(video_path, TEMP_PATH, export_path)


def create_question_video(export_path):
    combine_audio_and_video(WTP_START_VID,    WTP_START,    WTP_START_VIDEO_AUDIO)
    combine_audio_and_video(WTP_QUESTION_VID, WTP_QUESTION, WTP_QUESTION_VIDEO_AUDIO)
    combine_start_and_question(export_path)


if __name__ == "__main__":
    create_question_video(WTP_QUESTION_FULL)
    create_answer_video(
        bg_path=WTP_ANSWER,
        pokename_path=WTPIKACHU,
        video_path=WTP_ANSWER_VID,
        export_path=WTP_ANSWER_NAME_VIDEO,
    )
