using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;
[assembly: AssemblyTitle("映字舟 OCR")]
[assembly: AssemblyProduct("映字舟 OCR")]
[assembly: AssemblyVersion("2.3.1.0")]
[assembly: AssemblyFileVersion("2.3.1.0")]
class Launcher {
    static string LaunchError() {
        var culture = System.Globalization.CultureInfo.CurrentUICulture;
        switch(culture.TwoLetterISOLanguageName) {
            case "zh": return culture.Name == "zh-CN" ? "启动失败，请检查程序文件和运行环境。" : "啟動失敗，請檢查程式檔案和執行環境。";
            case "ja": return "起動できません。ファイルと実行環境を確認してください。";
            case "ko": return "시작할 수 없습니다. 프로그램 파일과 실행 환경을 확인하세요.";
            case "es": return "No se pudo iniciar. Revisa los archivos y las dependencias.";
            case "de": return "Start fehlgeschlagen. Dateien und Laufzeitumgebung prüfen.";
            case "fr": return "Échec du démarrage. Vérifiez les fichiers et les dépendances.";
            default: return "Startup failed. Check the application files and runtime.";
        }
    }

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
            if(!check)MessageBox.Show(LaunchError(),"GlyphSkiff OCR",MessageBoxButtons.OK,MessageBoxIcon.Warning);
            return 1;
        }
    }
}
