using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;
[assembly: AssemblyTitle("拾字 OCR")]
[assembly: AssemblyProduct("拾字 OCR")]
[assembly: AssemblyVersion("2.0.1.0")]
[assembly: AssemblyFileVersion("2.0.1.0")]
class Launcher {
    [STAThread] static int Main(string[] args) {
        string root=AppDomain.CurrentDomain.BaseDirectory;
        var python=Path.Combine(root,@".venv\Scripts\pythonw.exe");
        bool check=args.Length==1 && args[0]=="--self-test";
        try {
            string parameters="-B \""+Path.Combine(root,@"src\main.py")+"\"";
            if(check) parameters+=" --self-test";
            var si=new ProcessStartInfo(python,parameters) {
                WorkingDirectory=root, UseShellExecute=false, CreateNoWindow=true,
                WindowStyle=check ? ProcessWindowStyle.Hidden : ProcessWindowStyle.Normal
            };
            foreach(string env in new string[]{"PYTHONHOME","PYTHONPATH","QT_PLUGIN_PATH","QT_QPA_PLATFORM_PLUGIN_PATH","QT_QPA_PLATFORM","QT_SCALE_FACTOR","QT_SCREEN_SCALE_FACTORS"})si.EnvironmentVariables.Remove(env);
            if(check)si.EnvironmentVariables["QT_QPA_PLATFORM"]="offscreen";
            using (var p=Process.Start(si)) {
                if(check){p.WaitForExit();return p.ExitCode;}
                if(p.WaitForExit(1800)&&p.ExitCode!=0)throw new Exception();
            }
            return 0;
        }catch {
            if(!check)MessageBox.Show("启动失败。请按照 README 检查 .venv 和依赖，再从项目根目录打开。","拾字 OCR",MessageBoxButtons.OK,MessageBoxIcon.Warning);
            return 1;
        }
    }
}
