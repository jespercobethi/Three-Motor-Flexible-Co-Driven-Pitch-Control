const fs=require('fs');const path=require('path');
const sharp=require('C:/Users/xuan1/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp');
(async()=>{for(const name of ['fig_structure_three_branch','fig_information_flow']){
 const src=path.join(__dirname,name+'.svg');const out=path.join(__dirname,'../deliverables/figures',name+'.png');
 await sharp(fs.readFileSync(src),{density:180}).resize({width:2400}).png().toFile(out);
 console.log(JSON.stringify({diagram:name,output:out}));
}})().catch(e=>{console.error(e);process.exitCode=1;});
