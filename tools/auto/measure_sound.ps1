param([int]$Pid2)
Add-Type -TypeDefinition @'
using System;using System.Runtime.InteropServices;using System.Threading;
[ComImport,Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")]class En{}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]interface IEn{int a();int GetDefaultAudioEndpoint(int f,int r,out IDev d);}
[Guid("D666063F-1587-4E43-81F1-B948E807363F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]interface IDev{int Activate(ref Guid i,int c,IntPtr p,[MarshalAs(UnmanagedType.IUnknown)]out object o);}
[Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]interface IMgr{int a();int b();int GetSessionEnumerator(out ISE e);}
[Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]interface ISE{int GetCount(out int n);int GetSession(int i,[MarshalAs(UnmanagedType.IUnknown)]out object s);}
[Guid("bfb7ff88-7239-4fc9-8fa2-07c950be9c6d"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]interface IC2{int a();int b();int c();int d();int e();int f();int g();int h();int i();int j();int k();int GetProcessId(out int p);}
[Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]interface IMeter{int GetPeakValue(out float p);}
public class Mt{public static string Run(int pid){IDev d;((IEn)new En()).GetDefaultAudioEndpoint(0,1,out d);Guid g=typeof(IMgr).GUID;object o;d.Activate(ref g,23,IntPtr.Zero,out o);ISE e;((IMgr)o).GetSessionEnumerator(out e);int n;e.GetCount(out n);string r="";
for(int i=0;i<n;i++){object s;e.GetSession(i,out s);int p;((IC2)s).GetProcessId(out p);if(p!=pid)continue;float mx=0;int nz=0;for(int k=0;k<60;k++){float v;((IMeter)s).GetPeakValue(out v);if(v>mx)mx=v;if(v>0.0005)nz++;Thread.Sleep(50);}r+="session peak "+mx.ToString("0.000")+", active "+nz+"/60 samples\n";}return r==""?"no audio session for "+pid:r;}}
'@
[Mt]::Run($Pid2)
