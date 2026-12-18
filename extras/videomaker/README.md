# VideoMaker (optional, Windows 10/11 only)

A tiny C# tool that encodes H.264/AAC MP4 with Windows' built-in MediaComposition, for machines where you would
rather not use ffmpeg. yapreel uses ffmpeg by default; you never need this.

```powershell
cd extras\videomaker
dotnet build -c Release            # .NET 9 SDK; output: bin\Release\net9.0-windows10.0.19041.0\VideoMaker.exe
$env:YAPREEL_VIDEOMAKER = "$PWD\bin\Release\net9.0-windows10.0.19041.0\VideoMaker.exe"
```

Then `make_video(..., backend="videomaker")`. yapreel writes an MJPG AVI first and calls
`VideoMaker --mux video.avi narration.wav out.mp4 <width> <height> <bitrate>`.

Other modes: `VideoMaker --decode in.mp3 out.wav` (audio decode) and `VideoMaker timeline.txt audio.wav out.mp4`
(still pictures with durations, one `seconds<TAB>image path` per line).
