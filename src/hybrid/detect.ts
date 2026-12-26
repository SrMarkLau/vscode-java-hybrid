export type Detection = [string, number];
function version(s?: string): number | undefined {
  const m = /^(?:JavaSE-|JavaVersion\.VERSION_)?(?:1[._])?(\d{1,2})$/i.exec(s?.trim() ?? '');
  return m ? Number(m[1]) : undefined;
}
export function detect(name: string, text: string, properties = new Map<string, string>()) {
  const values: number[] = [];
  const add = (s?: string) => { const n = version(s); if (n) values.push(n); };
  if (name.endsWith('pom.xml')) {
    const xml = text.replace(/<!--[\s\S]*?-->/g, '');
    const props = new Map(Array.from(xml.matchAll(/<([\w.-]+)>\s*([^<]+?)\s*<\/\1>/g), m => [m[1],m[2]]));
    const resolve = (s?: string) => {
      for(let i=0;i<12;i++) {
        const ref=s?.trim().match(/^\$\{([\w.-]+)\}$/);
        if (!ref) return s;
        s=props.get(ref[1]);
      }
    };
    for (const k of ['release','source','target']) {
      add(resolve(props.get('maven.compiler.'+k)));
      for (const [plugin] of xml.matchAll(/<plugin>[\s\S]*?<\/plugin>/g)) {
        if (plugin.includes('maven-compiler-plugin')) add(resolve(plugin.match(new RegExp('<'+k+'>([^<]+)</'+k+'>'))?.[1]));
      }
      if (values.length) break;
    }
    if (!values.length) add(resolve(props.get('java.version')));
  } else if (name.includes('build.gradle')) {
    const code = text.replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*/g,'');
    for (const re of [/\boptions\.release\s*(?:\.set\(|=)\s*(\d+)/g,
      /\b(?:sourceCompatibility|targetCompatibility)\s*(?:=\s*)?["']?([\w.]+)/g,
      /JavaLanguageVersion\.of\(\s*(\d+)/g]) {
      for (const m of code.matchAll(re)) add(properties.get(m[1]) ?? m[1]);
      if (values.length) break;
    }
  } else if (name.endsWith('.classpath')) {
    add(text.match(/JavaSE-(1\.\d+|\d+)/)?.[1]);
  } else add(text.match(/^org\.eclipse\.jdt\.core\.compiler\.(?:source|compliance)\s*=\s*([\d.]+)/m)?.[1]);
  return values;
}
export function choose(mode: string, versions: number[], fallback?: string) {
  if (mode === 'legacy' || mode === 'modern') return mode;
  return (versions.length ? versions.includes(7) : version(fallback) === 7) ? 'legacy' : 'modern';
}
// Do not execute user build scripts or follow parents outside the scanned workspace.
export function detectWorkspace(files: Map<string, string>): Detection[] {
  const build: Detection[] = [], hints: Detection[] = [];
  for (const [file,text] of files) {
    if (file.endsWith('gradle.properties')) continue;
    if (/(?:^|\/)(?:\.java-version|\.tool-versions|\.sdkmanrc)$/.test(file)) {
      const raw=file.endsWith('.java-version')?text.trim():text.match(/^\s*java(?:\s*=\s*|\s+)([^\s#]+)/m)?.[1];
      const n=version(raw?.match(/^(?:[a-zA-Z_-]+-)?(?:jdk-?)?(1\.\d+|\d{1,2})(?:[u._+\s-]|$)/i)?.[1]);
      if(n) hints.push([file,n]);
      continue;
    }
    const props=new Map<string, string>();
    if(file.includes('build.gradle')) {
      const dir=file.slice(0,file.lastIndexOf('/')+1);
      for(const key of new Set(['gradle.properties',dir+'gradle.properties'])) {
        for(const m of (files.get(key)||'').matchAll(/^\s*([\w.-]+)\s*[:=]\s*([^\s#]+)/gm)) props.set(m[1],m[2]);
      }
    }
    for(const n of detect(file,text,props)) build.push([file,n]);
  }
  return build.length?build:hints;
}
