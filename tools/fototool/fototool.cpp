// Shinkansen Fototool: stops all trains of the add-on for screenshots, lets them run on, places extra trains.
// Talks to the module (0.8.0 or newer) through two text files in the work folder of the package, see drive/fototool.h.
#include <windows.h>
#include <commctrl.h>
#include <uxtheme.h>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
using namespace std;
enum{B_HALT=100,B_ZUG,B_WEG,C_PLAN,C_TOP,L_TYP,L_DIR,L_ORT,S_STATE,S_MSG,S_A,S_B,S_C,S_KEYS,T_TICK=1,K_HALT=1,K_ZUG,K_WEG};
static HWND win; static map<int,HWND> ctl; static HFONT fN,fB,fS; static int dpi=96; static HBRUSH bg; static wstring stateText,msgText; static COLORREF stateCol=0;
static bool connected=false,held=false,planOn=true; static int extras=0; static bool keysOk[4]={};
struct Folder{wstring path;long long beat=-1;ULONGLONG at=0;map<string,string> last;}; static vector<Folder> folders;
static long long nr=0,beat=0; static vector<string> cmds; static ULONGLONG lastWrite=0,lastScan=0,started=0; static bool dirty=false;
static int px(int v){return MulDiv(v,dpi,96);}

static void scan(const wstring&dir,int depth,vector<wstring>&out){                       // folders called "work" that hold the log of the module
    WIN32_FIND_DATAW f; HANDLE h=FindFirstFileW((dir+L"\\*").c_str(),&f); if(h==INVALID_HANDLE_VALUE)return;
    do{ if(!(f.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)||f.cFileName[0]==L'.')continue; wstring p=dir+L"\\"+f.cFileName; if(!lstrcmpiW(f.cFileName,L"work")){ if(GetFileAttributesW((p+L"\\n700s.log").c_str())!=INVALID_FILE_ATTRIBUTES)out.push_back(p); } else if(depth>0)scan(p,depth-1,out); }while(FindNextFileW(h,&f)); FindClose(h); }
static wstring env(const wchar_t*n){ wchar_t b[1024]; DWORD k=GetEnvironmentVariableW(n,b,1024); return k&&k<1024?wstring(b,k):L""; }
static void findFolders(){ vector<wstring> v; wstring pk=env(L"LOCALAPPDATA")+L"\\Packages"; WIN32_FIND_DATAW f; HANDLE h=FindFirstFileW((pk+L"\\Microsoft.Limitless_*").c_str(),&f);      // Microsoft Store
    if(h!=INVALID_HANDLE_VALUE){ do scan(pk+L"\\"+f.cFileName+L"\\LocalState\\WASM",2,v); while(FindNextFileW(h,&f)); FindClose(h); }
    scan(env(L"APPDATA")+L"\\Microsoft Flight Simulator 2024\\WASM",2,v);                                                                                                            // Steam
    for(auto&p:v)if(none_of(folders.begin(),folders.end(),[&](Folder&x){return x.path==p;})){Folder x;x.path=p;folders.push_back(x);dirty=true;} }
static void writeAll(){ string t="N7T1 "+to_string(++beat)+"\n"; for(auto&c:cmds)t+=c+"\n"; t+="ende\n"; lastWrite=GetTickCount64(); dirty=false;
    for(auto&f:folders){ HANDLE h=CreateFileW((f.path+L"\\n700s_tool.txt").c_str(),GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,0,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,0); if(h==INVALID_HANDLE_VALUE){dirty=true;continue;} DWORD n; WriteFile(h,t.data(),(DWORD)t.size(),&n,0); CloseHandle(h); } }
static void send(const string&c){ cmds.push_back(to_string(++nr)+" "+c); if(cmds.size()>8)cmds.erase(cmds.begin()); writeAll(); }
static wstring wide(const string&s){ int n=MultiByteToWideChar(CP_UTF8,0,s.data(),(int)s.size(),0,0); wstring w(n,0); MultiByteToWideChar(CP_UTF8,0,s.data(),(int)s.size(),&w[0],n); return w; }
static void readStatus(Folder&f){                                                       // f.last keeps the last complete status, f.at the time it last changed
    HANDLE h=CreateFileW((f.path+L"\\n700s_status.txt").c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,0,OPEN_EXISTING,0,0); if(h==INVALID_HANDLE_VALUE)return;
    char b[4096]; DWORD n=0; ReadFile(h,b,sizeof b,&n,0); CloseHandle(h); string t(b,n); if(t.compare(0,5,"N7S1 ")||t.find("\nende")==string::npos)return;       // the module is just writing
    long long x=atoll(t.c_str()+5); if(x==f.beat)return; if(f.beat!=-1)f.at=GetTickCount64(); f.beat=x;                                                           // the first one may be left over from an earlier flight
    for(size_t p=0;p<t.size();){ size_t e=min(t.find('\n',p),t.size()); string l=t.substr(p,e-p); size_t q=l.find('='); if(q!=string::npos)f.last[l.substr(0,q)]=l.substr(q+1); p=e+1; } }

static void text(int id,const wstring&t){ wchar_t b[512]; GetWindowTextW(ctl[id],b,512); if(t!=b){SetWindowTextW(ctl[id],t.c_str());InvalidateRect(ctl[id],0,TRUE);} }
static void show(){ for(int i:{B_HALT,B_ZUG,B_WEG,C_PLAN})EnableWindow(ctl[i],connected&&(i!=B_WEG||extras>0)); text(B_HALT,held?L"Weiterfahren":L"Alle Züge anhalten"); SendMessageW(ctl[C_PLAN],BM_SETCHECK,planOn?BST_CHECKED:BST_UNCHECKED,0); InvalidateRect(ctl[B_HALT],0,FALSE); text(S_STATE,stateText); text(S_MSG,msgText); }
static void tick(){ ULONGLONG now=GetTickCount64(); if(!lastScan||now-lastScan>5000){lastScan=now;findFolders();} if(dirty||now-lastWrite>2000)writeAll();
    map<string,string> m; bool c=false; for(auto&f:folders){ readStatus(f); if(f.at&&now-f.at<4000){c=true;m=f.last;} }
    connected=c; if(c){ auto I=[&](const char*k){return atoi(m[k].c_str());}; long long done=atoll(m["fertig"].c_str()); if(done>=nr||cmds.empty()){held=I("halt");planOn=I("plan");} extras=I("gesetzt"); wchar_t b[200];
        if(!I("flug"))stateText=L"Verbunden, warte auf einen geladenen Flug",stateCol=RGB(180,110,0);
        else { int z=I("zuege"),a=I("aufgebaut"); swprintf(b,200,L"%ls  %d %ls in der Nähe%ls",I("pause")?L"Simulator pausiert.":held?L"Alle Züge stehen.":L"Verbunden.",z,z==1?L"Zug":L"Züge",a<z?L", Wagen werden aufgebaut":extras?(L", davon "+to_wstring(extras)+L" gesetzt").c_str():L""); stateText=b; stateCol=held?RGB(190,30,30):RGB(0,120,60); }
        msgText=cmds.empty()?L"":done>=nr?wide(m["meldung"]):L"Wird gesendet ..."; }
    else { held=false; planOn=true; extras=0; stateCol=RGB(120,120,120); msgText=L""; if(folders.empty())stateText=L"Kein Fahrmodul gefunden. Simulator mit den Zügen einmal starten."; else if(now-started<5000)stateText=L"Suche das Fahrmodul ..."; else stateText=L"Keine Antwort. Läuft ein Flug, und ist Modul 0.8.0 eingebaut?"; }
    show(); }
static int sel(int id){return (int)SendMessageW(ctl[id],CB_GETCURSEL,0,0);}
static void doHalt(){ if(!connected)return; held=!held; send(held?"halt":"weiter"); show(); }
static void doZug(){ if(connected)send("zug "+to_string(sel(L_TYP))+" "+to_string(sel(L_DIR))+" "+to_string(sel(L_ORT))); }
static HWND mk(int id,const wchar_t*cls,const wchar_t*t,DWORD st,int x,int y,int w,int h,HFONT f){ HWND c=CreateWindowExW(0,cls,t,WS_CHILD|WS_VISIBLE|st,px(x),px(y),px(w),px(h),win,(HMENU)(INT_PTR)id,GetModuleHandleW(0),0); SendMessageW(c,WM_SETFONT,(WPARAM)f,TRUE); ctl[id]=c; return c; }
static const int W=400,H=404;
static void build(){ auto font=[&](int s,int w){return CreateFontW(-px(s),0,0,0,w,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");}; fN=font(14,400); fB=font(19,600); fS=font(12,400);
    mk(S_STATE,L"STATIC",L"",SS_NOPREFIX|SS_ENDELLIPSIS,16,12,368,20,fN);
    mk(B_HALT,L"BUTTON",L"Alle Züge anhalten",BS_OWNERDRAW|WS_TABSTOP,16,40,368,56,fB);
    const wchar_t*lab[3]={L"Zug",L"Richtung",L"Ort"}; int ids[3]={S_A,S_B,S_C},box[3]={L_TYP,L_DIR,L_ORT}; for(int i=0;i<3;i++){ mk(ids[i],L"STATIC",lab[i],0,16,118+i*34,70,20,fN); mk(box[i],L"COMBOBOX",L"",CBS_DROPDOWNLIST|WS_TABSTOP|WS_VSCROLL,90,114+i*34,294,200,fN); }
    for(auto t:{L"Nozomi",L"Hikari",L"Kodama",L"Doctor Yellow"})SendMessageW(ctl[L_TYP],CB_ADDSTRING,0,(LPARAM)t); for(auto t:{L"nach Hakata",L"nach Tokio"})SendMessageW(ctl[L_DIR],CB_ADDSTRING,0,(LPARAM)t); for(auto t:{L"direkt an der Kamera",L"fährt in 20 Sekunden vorbei",L"am nächsten Bahnsteig, Türen offen"})SendMessageW(ctl[L_ORT],CB_ADDSTRING,0,(LPARAM)t); for(int i:box)SendMessageW(ctl[i],CB_SETCURSEL,0,0);
    mk(B_ZUG,L"BUTTON",L"Zug setzen",WS_TABSTOP,16,220,180,34,fN); mk(B_WEG,L"BUTTON",L"Gesetzte Züge entfernen",WS_TABSTOP,204,220,180,34,fN);
    mk(S_MSG,L"STATIC",L"",SS_NOPREFIX,16,264,368,38,fN);
    mk(C_PLAN,L"BUTTON",L"Fahrplanzüge zeigen",BS_CHECKBOX|WS_TABSTOP,16,306,176,22,fN); mk(C_TOP,L"BUTTON",L"Immer im Vordergrund",BS_AUTOCHECKBOX|WS_TABSTOP,204,306,180,22,fN);
    wstring k=L"Tasten, auch im Simulator (Strg+Umschalt+...):\n"; k+=keysOk[K_HALT]?L"F9 anhalten/weiter":L"F9 belegt"; k+=keysOk[K_ZUG]?L",  F10 Zug setzen":L",  F10 belegt"; k+=keysOk[K_WEG]?L",  F11 entfernen":L",  F11 belegt"; mk(S_KEYS,L"STATIC",k.c_str(),SS_NOPREFIX,16,346,368,40,fS); }
static void sizeWin(){ RECT r={0,0,px(W),px(H)}; AdjustWindowRectEx(&r,WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX,FALSE,0); SetWindowPos(win,0,0,0,r.right-r.left,r.bottom-r.top,SWP_NOMOVE|SWP_NOZORDER); }
static LRESULT CALLBACK proc(HWND h,UINT m,WPARAM w,LPARAM l){ switch(m){
    case WM_TIMER:tick();return 0;
    case WM_HOTKEY:if(w==K_HALT)doHalt();else if(w==K_ZUG)doZug();else if(w==K_WEG&&connected)send("weg");return 0;
    case WM_COMMAND:if(HIWORD(w)!=BN_CLICKED)return 0; switch(LOWORD(w)){case B_HALT:doHalt();break;case B_ZUG:doZug();break;case B_WEG:send("weg");break;case C_PLAN:planOn=!planOn;send(planOn?"plan 1":"plan 0");show();break;case C_TOP:SetWindowPos(h,SendMessageW(ctl[C_TOP],BM_GETCHECK,0,0)==BST_CHECKED?HWND_TOPMOST:HWND_NOTOPMOST,0,0,0,0,SWP_NOMOVE|SWP_NOSIZE);break;} return 0;
    case WM_DRAWITEM:{ auto*d=(DRAWITEMSTRUCT*)l; if(d->CtlID!=B_HALT)break; COLORREF c=d->itemState&ODS_DISABLED?RGB(170,175,182):held?RGB(0,125,70):RGB(190,30,30); if(d->itemState&ODS_SELECTED)c=RGB(GetRValue(c)*8/10,GetGValue(c)*8/10,GetBValue(c)*8/10); HBRUSH b=CreateSolidBrush(c); HPEN p=CreatePen(PS_SOLID,1,c); FillRect(d->hDC,&d->rcItem,bg); auto ob=SelectObject(d->hDC,b),op=SelectObject(d->hDC,p); RoundRect(d->hDC,d->rcItem.left,d->rcItem.top,d->rcItem.right,d->rcItem.bottom,px(10),px(10)); SelectObject(d->hDC,ob);SelectObject(d->hDC,op);DeleteObject(b);DeleteObject(p); wchar_t t[64]; GetWindowTextW(d->hwndItem,t,64); SetBkMode(d->hDC,TRANSPARENT);SetTextColor(d->hDC,RGB(255,255,255));SelectObject(d->hDC,fB); DrawTextW(d->hDC,t,-1,&d->rcItem,DT_CENTER|DT_VCENTER|DT_SINGLELINE); if(d->itemState&ODS_FOCUS&&!(d->itemState&ODS_NOFOCUSRECT)){RECT r=d->rcItem;InflateRect(&r,-px(4),-px(4));DrawFocusRect(d->hDC,&r);} return TRUE; }
    case WM_CTLCOLORSTATIC:SetBkMode((HDC)w,TRANSPARENT); SetTextColor((HDC)w,(HWND)l==ctl[S_STATE]?stateCol:(HWND)l==ctl[S_KEYS]?RGB(110,110,110):RGB(30,30,30)); return (LRESULT)bg;
    case WM_CLOSE:if(connected){ if(!planOn)cmds.push_back(to_string(++nr)+" plan 1"); if(held)cmds.push_back(to_string(++nr)+" weiter"); writeAll(); } DestroyWindow(h);return 0;       // nobody could let the trains run on without the tool
    case WM_DESTROY:PostQuitMessage(0);return 0; } return DefWindowProcW(h,m,w,l); }
int WINAPI wWinMain(HINSTANCE hi,HINSTANCE,PWSTR,int sw){ CreateMutexW(0,TRUE,L"ShinkansenFototool"); if(GetLastError()==ERROR_ALREADY_EXISTS){ if(HWND o=FindWindowW(L"ShinkansenFototool",0)){ShowWindow(o,SW_RESTORE);SetForegroundWindow(o);} return 0; }
    INITCOMMONCONTROLSEX ic={sizeof ic,ICC_STANDARD_CLASSES}; InitCommonControlsEx(&ic); { HDC s=GetDC(0); dpi=GetDeviceCaps(s,LOGPIXELSX); ReleaseDC(0,s); }
    FILETIME ft; GetSystemTimeAsFileTime(&ft); beat=nr=(long long)((((unsigned long long)ft.dwHighDateTime<<32|ft.dwLowDateTime)-116444736000000000ull)/10000); started=GetTickCount64();       // numbers always grow, also from one start to the next
    bg=CreateSolidBrush(RGB(246,247,249)); WNDCLASSW c={}; c.lpfnWndProc=proc;c.hInstance=hi;c.hbrBackground=bg;c.lpszClassName=L"ShinkansenFototool";c.hCursor=LoadCursorW(0,(LPCWSTR)IDC_ARROW);c.hIcon=LoadIconW(hi,(LPCWSTR)1); RegisterClassW(&c);
    win=CreateWindowExW(0,c.lpszClassName,L"Shinkansen Fototool",WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX,CW_USEDEFAULT,CW_USEDEFAULT,400,400,0,0,hi,0);
    int vk[4]={0,VK_F9,VK_F10,VK_F11}; for(int i=1;i<4;i++)keysOk[i]=RegisterHotKey(win,i,MOD_CONTROL|MOD_SHIFT|MOD_NOREPEAT,vk[i]); build(); sizeWin(); tick(); ShowWindow(win,sw); SetTimer(win,T_TICK,250,0);
    MSG m; while(GetMessageW(&m,0,0,0)>0){ if(!IsDialogMessageW(win,&m)){TranslateMessage(&m);DispatchMessageW(&m);} } return 0; }
