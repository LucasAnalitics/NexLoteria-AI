$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
function SaveText($file,$body) { [IO.File]::WriteAllText((Join-Path $PWD $file),$body,[Text.UTF8Encoding]::new($false)) }
New-Item -ItemType Directory -Force src,ui | Out-Null
$html=[IO.File]::ReadAllText((Resolve-Path '../frontend/public/NexLoteria-Lotofacil.html'))
if (!$html.Contains('function commit(next,list){')) { throw 'Interface incompatível com Desktop 2.0' }
$html=$html.Replace('LOCAL 1.4','DESKTOP 2.0').Replace('<script>', '<script type="module">')
$html=$html.Replace('function commit(next,list){',@'
let writes=Promise.resolve()
function commit(next,list){
 const payload=JSON.stringify({rows:next,games:list})
 writes=writes.then(()=>window.__TAURI__.core.invoke('save_state',{payload})).catch(()=>{
   $('notice').textContent='Falha ao gravar no SQLite. Salve o backup antes de fechar.'
 })
'@)
$html=$html.Replace("const stored=JSON.parse(localStorage.getItem(key)||'null')",@'
 const saved=await window.__TAURI__.core.invoke('read_state')
 const stored=JSON.parse(saved||localStorage.getItem(key)||'null')
'@)
$html=$html.Replace("catch{\$('msg').textContent='Não foi possível recuperar os dados locais.'}", "catch{\$('msg').textContent='Falha ao abrir a base. Não houve substituição automática.';throw Error('Base indisponível')}")
SaveText 'ui/index.html' $html
SaveText 'Cargo.toml' @'
[package]
name="nexloteria"
version="2.0.0"
edition="2021"
[build-dependencies]
tauri-build="2"
[dependencies]
tauri="2"
rusqlite={version="0.32",features=["bundled"]}
serde_json="1"
tauri-plugin-single-instance="2"
'@
SaveText 'build.rs' 'fn main(){tauri_build::build()}'
SaveText 'src/main.rs' @'
#![windows_subsystem="windows"]
use tauri::Manager;
use rusqlite::Connection;
fn db(app:&tauri::AppHandle)->Result<Connection,String>{
 let dir=app.path().app_local_data_dir().map_err(|e|e.to_string())?;
 std::fs::create_dir_all(&dir).map_err(|e|e.to_string())?;
 let c=Connection::open(dir.join("lotofacil.sqlite3")).map_err(|e|e.to_string())?;
 c.execute_batch("CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY, data TEXT NOT NULL)").map_err(|e|e.to_string())?;
 Ok(c)
}
#[tauri::command]
fn read_state(app:tauri::AppHandle)->Result<Option<String>,String>{
 use rusqlite::OptionalExtension;
 db(&app)?.query_row("SELECT data FROM state WHERE id=1",[],|r|r.get(0)).optional().map_err(|e|e.to_string())
}
#[tauri::command]
fn save_state(app:tauri::AppHandle,payload:String)->Result<(),String>{
 if payload.len()>16000000{return Err("Tamanho inválido".into())}
 let v:serde_json::Value=serde_json::from_str(&payload).map_err(|e|e.to_string())?;
 if !v["rows"].is_array()||!v["games"].is_array(){return Err("Formato inválido".into())}
 let mut c=db(&app)?;
 let tx=c.transaction().map_err(|e|e.to_string())?;
 tx.execute("INSERT OR REPLACE INTO state SELECT 2,data FROM state WHERE id=1",[]).map_err(|e|e.to_string())?;
 tx.execute("INSERT OR REPLACE INTO state VALUES(1,?1)",[payload]).map_err(|e|e.to_string())?;
 tx.commit().map_err(|e|e.to_string())
}
fn main(){
 tauri::Builder::default().plugin(tauri_plugin_single_instance::init(|app,_,_|{
  if let Some(w)=app.get_webview_window("main"){let _=w.unminimize();let _=w.set_focus();}
 })).invoke_handler(tauri::generate_handler![read_state,save_state])
 .run(tauri::generate_context!()).expect("NexLoteria");
}
'@
SaveText 'tauri.conf.json' @'
{
 "productName":"NexLoteria AI","version":"2.0.0","identifier":"com.nexora.nexloteria",
 "build":{"frontendDist":"ui"},
 "app":{"withGlobalTauri":true,"windows":[{"title":"NexLoteria AI • Nexora Technologies","width":980,"height":790,"minWidth":480,"minHeight":500}]},
 "bundle":{"active":true,"targets":["nsis"],"icon":["icons/icon.ico"],"windows":{"nsis":{"installMode":"currentUser","languages":["PortugueseBR","English"]}}}
}
'@
Add-Type -AssemblyName System.Drawing
$img=[Drawing.Bitmap]::new(512,512)
$g=[Drawing.Graphics]::FromImage($img)
$g.Clear([Drawing.Color]::FromArgb(16,16,38))
$g.DrawString('N',[Drawing.Font]::new('Arial',260,[Drawing.FontStyle]::Bold),[Drawing.Brushes]::Turquoise,65,50)
$g.FillEllipse([Drawing.Brushes]::MediumPurple,370,80,78,78)
$img.Save((Join-Path $PWD 'logo.png'),[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose();$img.Dispose()
npx.cmd --yes --package "@tauri-apps/cli@2" tauri icon logo.png
if ($LASTEXITCODE) {throw 'Erro no ícone'}
npx.cmd --yes --package "@tauri-apps/cli@2" tauri build --bundles nsis
if ($LASTEXITCODE) {throw 'Erro no build'}
