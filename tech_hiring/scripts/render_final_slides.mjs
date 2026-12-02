// Render the finalized PPTX for a font-faithful submission PDF.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const build=path.join(root,'.slide-build');
const require=createRequire(path.join(build,'package.json'));
const {FileBlob,PresentationFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const deck=await PresentationFile.importPptx(await FileBlob.load(path.join(root,'presentation/tech_hiring_presentation.pptx')));
for(let i=0;i<deck.slides.items.length;i++){
  const png=await deck.export({slide:deck.slides.items[i],format:'png',scale:2});
  await fs.writeFile(path.join(build,`final-slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));
}
console.log(`Rendered ${deck.slides.items.length} finalized slides at double resolution.`);
