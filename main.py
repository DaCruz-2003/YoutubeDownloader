from pytubefix import YouTube
from pytubefix.cli import on_progress

url = "https://youtu.be/KrZQjb75py8?si=jqm0oRevCGyDZITI"

destino= "Videos"

yt = YouTube(url, on_progress_callback=on_progress)
print("Titulo:",yt.title)
print("Canal:",yt.author)
print("Data de Publicacao:",yt.publish_date)

yd = yt.streams.get_audio_only()
ys = yt.streams.get_highest_resolution()
ys.download(output_path=destino)
yd.download(output_path=destino)