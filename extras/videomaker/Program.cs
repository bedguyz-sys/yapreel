// Renders an MP4 (1080p H.264 + AAC) from still images and one narration WAV with Windows' built-in
// MediaComposition (no ffmpeg). Usage: VideoMaker <timeline.txt> <audio.wav> <out.mp4>
// timeline.txt: one line per clip "<seconds>\t<absolute image path>"
using System.Globalization;
using Windows.Media.Editing;
using Windows.Media.MediaProperties;
using Windows.Media.Transcoding;
using Windows.Storage;

if (args.Length == 3 && args[0] == "--decode")
{   // MP4 -> WAV, to inspect what the encoder did to the audio
    var src = await StorageFile.GetFileFromPathAsync(Path.GetFullPath(args[1]));
    var dstDir = await StorageFolder.GetFolderFromPathAsync(Path.GetDirectoryName(Path.GetFullPath(args[2])));
    var dst = await dstDir.CreateFileAsync(Path.GetFileName(args[2]), CreationCollisionOption.ReplaceExisting);
    var tr = new MediaTranscoder();
    var wp = MediaEncodingProfile.CreateWav(AudioEncodingQuality.High); wp.Video = null;
    var prep = await tr.PrepareFileTranscodeAsync(src, dst, wp);
    if (!prep.CanTranscode) { Console.WriteLine("cannot: " + prep.FailureReason); return 1; }
    await prep.TranscodeAsync();
    var size = (await dst.GetBasicPropertiesAsync()).Size;
    Console.WriteLine($"decoded {size} bytes"); return size > 1000 ? 0 : 1;
}
if ((args.Length == 4 || args.Length == 7) && args[0] == "--mux")
{   // video file (any format Windows decodes) + narration WAV -> H.264/AAC MP4; optional: width height video-bitrate (small copy)
    var mc = new MediaComposition();
    mc.Clips.Add(await MediaClip.CreateFromFileAsync(await StorageFile.GetFileFromPathAsync(Path.GetFullPath(args[1]))));
    mc.BackgroundAudioTracks.Add(await BackgroundAudioTrack.CreateFromFileAsync(await StorageFile.GetFileFromPathAsync(Path.GetFullPath(args[2]))));
    string op4 = Path.GetFullPath(args[3]);
    var of = await (await StorageFolder.GetFolderFromPathAsync(Path.GetDirectoryName(op4))).CreateFileAsync(Path.GetFileName(op4), CreationCollisionOption.ReplaceExisting);
    var pr = MediaEncodingProfile.CreateMp4(VideoEncodingQuality.HD1080p);
    pr.Video.Width = 1920; pr.Video.Height = 1080; pr.Video.FrameRate.Numerator = 30; pr.Video.FrameRate.Denominator = 1; pr.Video.Bitrate = 8_000_000;
    if (args.Length == 7)
    {
        pr.Video.Width = uint.Parse(args[4]); pr.Video.Height = uint.Parse(args[5]); pr.Video.Bitrate = uint.Parse(args[6]);
        pr.Audio.Bitrate = 96_000;
    }
    var rop = mc.RenderToFileAsync(of, MediaTrimmingPreference.Precise, pr);
    int lq = -1; rop.Progress = (_, p) => { int q = (int)p / 10; if (q != lq) { lq = q; Console.WriteLine($"  {p:F0}%"); } };
    var rr = await rop; Console.WriteLine($"result: {rr}"); return rr == TranscodeFailureReason.None ? 0 : 1;
}
if (args.Length < 3) { Console.Error.WriteLine("usage: VideoMaker timeline.txt audio.wav out.mp4"); return 2; }
var comp = new MediaComposition();
double total = 0;
foreach (var line in File.ReadAllLines(args[0]))
{
    if (string.IsNullOrWhiteSpace(line)) continue;
    var parts = line.Split('\t');
    double sec = double.Parse(parts[0], CultureInfo.InvariantCulture);
    var img = await StorageFile.GetFileFromPathAsync(parts[1]);
    comp.Clips.Add(await MediaClip.CreateFromImageFileAsync(img, TimeSpan.FromSeconds(sec)));
    total += sec;
}
var wav = await StorageFile.GetFileFromPathAsync(args[1]);
comp.BackgroundAudioTracks.Add(await BackgroundAudioTrack.CreateFromFileAsync(wav));
string outPath = Path.GetFullPath(args[2]);
Directory.CreateDirectory(Path.GetDirectoryName(outPath));
var folder = await StorageFolder.GetFolderFromPathAsync(Path.GetDirectoryName(outPath));
var outFile = await folder.CreateFileAsync(Path.GetFileName(outPath), CreationCollisionOption.ReplaceExisting);
var profile = MediaEncodingProfile.CreateMp4(VideoEncodingQuality.HD1080p);
profile.Video.Width = 1920; profile.Video.Height = 1080;
profile.Video.FrameRate.Numerator = 30; profile.Video.FrameRate.Denominator = 1;
profile.Video.Bitrate = 6_000_000;
Console.WriteLine($"clips {comp.Clips.Count}, {total:F1} s -> {outPath}");
var op = comp.RenderToFileAsync(outFile, MediaTrimmingPreference.Precise, profile);
int last = -1;
op.Progress = (_, p) => { int q = (int)p / 10; if (q != last) { last = q; Console.WriteLine($"  {p:F0}%"); } };
var result = await op;
Console.WriteLine($"result: {result}");
return result == TranscodeFailureReason.None ? 0 : 1;
