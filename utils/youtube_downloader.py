import asyncio
from pytube import YouTube
import os

async def download_youtube_audio(url: str, output_path: str = "music/"):
    """Download audio from YouTube."""
    try:
        yt = YouTube(url)
        audio = yt.streams.filter(only_audio=True).first()
        
        # Download
        out_file = audio.download(output_path=output_path)
        
        # Convert to mp3 if needed
        base, ext = os.path.splitext(out_file)
        new_file = base + '.mp3'
        os.rename(out_file, new_file)
        
        return new_file, yt.title, yt.author
    except Exception as e:
        raise Exception(f"YouTube download failed: {str(e)}")