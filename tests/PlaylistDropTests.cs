using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Windows;
using LiteMp4;

namespace PlaylistDropTests
{
    internal static class Program
    {
        private static void SetField(PlayerWindow window, string name, object value)
        {
            typeof(PlayerWindow).GetField(name, BindingFlags.NonPublic | BindingFlags.Instance)
                .SetValue(window, value);
        }

        private static T GetField<T>(PlayerWindow window, string name)
        {
            return (T)typeof(PlayerWindow).GetField(name, BindingFlags.NonPublic | BindingFlags.Instance)
                .GetValue(window);
        }

        [STAThread]
        private static int Main()
        {
            if (Application.Current == null)
                new Application();
            string root = AppDomain.CurrentDomain.BaseDirectory;
            string a = Path.Combine(root, "drop-a.mp4");
            string b = Path.Combine(root, "drop-b.mp4");
            string c = Path.Combine(root, "drop-c.mp4");
            foreach (string path in new[] { a, b, c })
                File.WriteAllText(path, String.Empty);
            PlayerWindow window = new PlayerWindow();
            try
            {
                List<string> playlist = GetField<List<string>>(window, "playlist");
                playlist.Add(a);
                SetField(window, "currentIndex", 0);
                SetField(window, "currentPath", a);
                SetField(window, "hasMedia", true);
                SetField(window, "isPlaying", true);
                DataObject data = new DataObject(DataFormats.FileDrop, new[] { b, c });
                typeof(PlayerWindow).GetMethod("OpenDroppedFiles",
                    BindingFlags.NonPublic | BindingFlags.Instance).Invoke(window,
                        new object[] { data, true });

                if (playlist.Count != 3 || playlist[0] != a || playlist[1] != b || playlist[2] != c)
                    throw new Exception("Playlist drop did not append all files in selection order");
                if (GetField<int>(window, "currentIndex") != 0 ||
                    GetField<string>(window, "currentPath") != a ||
                    !GetField<bool>(window, "isPlaying"))
                {
                    throw new Exception("Playlist append interrupted current playback");
                }
                Console.WriteLine("PASS: playlist drop appends files without interrupting playback");
                return 0;
            }
            finally
            {
                window.Close();
                foreach (string path in new[] { a, b, c })
                    if (File.Exists(path)) File.Delete(path);
            }
        }
    }
}
