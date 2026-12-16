using System.IO;
using UnityEngine;

namespace KoiPond.Dev
{
    // Dev-only: renders the camera to PNG frames at a fixed rate in Play mode (for review videos).
    public class FrameCapture : MonoBehaviour
    {
        public Camera cam;
        public int width = 540, height = 1170;
        public float fps = 24f, seconds = 8f, startDelay = 1f;
        public string folder = "Captures/F5_swim";

        RenderTexture rt; Texture2D tex; int frame; float next;

        void Start()
        {
            if (cam == null) cam = Camera.main;
            Time.captureFramerate = Mathf.RoundToInt(fps);
            rt = new RenderTexture(width, height, 24);
            tex = new Texture2D(width, height, TextureFormat.RGB24, false);
            Directory.CreateDirectory(folder);
            next = startDelay;
        }

        void LateUpdate()
        {
            if (frame >= fps * seconds || Time.time < next) return;
            next += 1f / fps;
            cam.targetTexture = rt; cam.Render(); cam.targetTexture = null;
            RenderTexture.active = rt;
            tex.ReadPixels(new Rect(0, 0, width, height), 0, 0); tex.Apply();
            RenderTexture.active = null;
            File.WriteAllBytes(Path.Combine(folder, string.Format("f_{0:0000}.png", frame++)), tex.EncodeToPNG());
            if (frame >= fps * seconds) { Time.captureFramerate = 0; Debug.Log("[FrameCapture] done " + frame); }
        }
    }
}
