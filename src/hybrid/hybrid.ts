import * as v from 'vscode';
import * as path from 'path';
import * as fs from 'fs';
import { choose, detectWorkspace, Detection } from './detect';
import { register, JavaApi } from './junit';

interface Client {
  activate(context: v.ExtensionContext): PromiseLike<JavaApi | undefined>;
  deactivate?(): unknown;
}
interface Runtime { name: string; default?: boolean }
const {workspace:w, window:ui, Uri} = v;
let client: Client | undefined;
async function scan() {
  const found: Detection[] = [];
  for (const root of w.workspaceFolders || []) {
    const entries = new Map<string, string>();
    const files = await w.findFiles(new v.RelativePattern(root,'**/{pom.xml,build.gradle,build.gradle.kts,gradle.properties,.java-version,.tool-versions,.sdkmanrc,.classpath,.settings/org.eclipse.jdt.core.prefs}'),
      '**/{node_modules,.git,target,build,.gradle,.metadata,bin,out}/**', 150);
    for (const uri of files) {
      try {
        if ((await w.fs.stat(uri)).size > 1048576) continue;
        entries.set(path.posix.relative(root.uri.path,uri.path),Buffer.from(await w.fs.readFile(uri)).toString());
      } catch (e) { console.warn('Java Hybrid',String(e)); }
    }
    for (const [file,n] of detectWorkspace(entries)) {
      found.push([w.asRelativePath(Uri.joinPath(root.uri,file)),n]);
    }
  }
  return found;
}
function legacyContext(c: v.ExtensionContext): v.ExtensionContext {
  const root = Uri.joinPath(c.extensionUri,'legacy');
  const overrides: Record<string, unknown> = {extensionPath:root.fsPath,extensionUri:root,asAbsolutePath:(p: string)=>path.resolve(root.fsPath,p)};
  for (const k of ['storage','globalStorage']) {
    const uri = k === 'storage' ? c.storageUri : c.globalStorageUri;
    if (uri) {
      const dir = Uri.joinPath(uri,'hybrid-legacy');
      fs.mkdirSync(dir.fsPath,{recursive:true});
      overrides[k+'Uri']=dir;
      overrides[k+'Path']=dir.fsPath;
    }
  }
  return Object.create(c,Object.getOwnPropertyDescriptors(overrides));
}
export async function activate(c: v.ExtensionContext) {
  const mode = w.getConfiguration('javaHybrid').get<keyof typeof labels>('mode','auto');
  const found = mode === 'auto' ? await scan() : [];
  const versions = found.map(x=>x[1]);
  const def = w.getConfiguration('java').get<Runtime[]>('configuration.runtimes',[]).find(r=>r.default)?.name;
  const engine = choose(mode,versions,def);
  const legacy = engine==='legacy';
  const status = ui.createStatusBarItem(v.StatusBarAlignment.Right, 45);
  const labels = {auto:v.l10n.t('Automatic'),legacy:v.l10n.t('Legacy (Java 7)'),modern:v.l10n.t('Modern (Java 8+)')};
  status.text = '$(server) ' + (legacy?v.l10n.t('Java Legacy'):v.l10n.t('Java Modern'));
  status.tooltip = ['Java Hybrid · '+labels[mode], ...found.slice(0,12).map(x=>x.join(' → ')), v.l10n.t('Click to switch engines')].join('\n');
  status.command='javaHybrid.select';
  status.show();
  console.log('[Java Hybrid]',engine,mode,found.slice(0,12));
  c.subscriptions.push(status,v.commands.registerCommand(status.command,async()=>{
    const pick = await ui.showQuickPick(Object.entries(labels).map(([id,label])=>({id,label})),{title:v.l10n.t('Java Hybrid — Select an engine and reload the window')});
    if (!pick) return;
    await w.getConfiguration('javaHybrid').update('mode',pick.id,w.workspaceFolders?.length?v.ConfigurationTarget.Workspace:v.ConfigurationTarget.Global);
    await v.commands.executeCommand('workbench.action.reloadWindow');
  }));
  if (legacy && versions.some(n=>n>7)) ui.showWarningMessage(v.l10n.t('Multiple Java versions detected. The legacy engine applies to this window. Open modern projects in another window.'));
  if (legacy && !w.getConfiguration('java').get<Runtime[]>('configuration.runtimes',[]).some(r=>r.name==='JavaSE-1.7'))
    ui.setStatusBarMessage(v.l10n.t('To use JDK 7 libraries, configure JavaSE-1.7 in java.configuration.runtimes.'),15000);
  const selected: Client = legacy ? require('./legacy/dist/extension') : require('./dist/extension');
  client = selected;
  const api=await selected.activate(legacy?legacyContext(c):c);
  if(api) register(c,api);
  return api;
}
export const deactivate = () => client?.deactivate?.();
