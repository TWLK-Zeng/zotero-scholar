// Executes only the test-generated handoff inside a mock. No Zotero process is used.
const fs=require('node:fs'), assert=require('node:assert/strict');
const [path, mode]=process.argv.slice(2);
const folders=[{id:1,key:"ROOT0001",name:"Cities",libraryID:1},
    {id:2,key:"FOLD0001",name:"Streets",parentID:1},{id:3,key:"FOLD0002",name:"Mobility",parentID:1}];
let writes=0;
const records=[], notes=[], attachments=[];
class Item {
    constructor(kind) {this.kind=kind;this.cols=[];this.tags=[];this.fields={};}
    getField(k) {return this.fields[k]||"";}
    getCreators(){return [{lastName:"Lee"}];}
    setField(k,v) {this.fields[k]=v;}
    isRegularItem() {return this.kind==="journalArticle";}
    getCollections(){return this.cols;}
    getTags(){return this.tags.map(tag=>({tag}));}
    getNotes(){return [];}
    getAttachments(){return [];}
    setCreators(v){this.creators=v;}
    addToCollection(k){this.cols.push(k);}
    addTag(t){this.tags.push(t);}
    setNote(v){this.body=v;}
    getNoteTitle(){return this.body.replace(/<[^>]+>/g,"");}
    async saveTx(){
        writes++;
        if(this.kind==="note"){
            if(mode==="partial")throw Error("test failure");
            notes.push(this);return;
        }
        if(!this.id){this.id=records.length+1;this.key="MOCK"+this.id;records.push(this);}
    }
}
class Collection {
    async saveTx(){writes++;this.key="MOCK9999";this.id=10;folders.push(this);}
}
const existing=Object.assign(new Item("journalArticle"),{id:1,key:"ITEM0001",itemTypeID:4,libraryID:1,
    fields:{title:"Measuring shade on walking routes",date:"2025-00-00 2025"},cols:[1],tags:["Walking"]});
records.push(existing);
const win={confirm:()=>mode!=="cancel",crypto:require("node:crypto").webcrypto,
    IOUtils:{read:async file=>fs.readFileSync(file)}};
const Z={getMainWindow:()=>win,Libraries:{userLibraryID:1,get:()=>({editable:true,filesEditable:true})},
    Collections:{getByLibraryAndKey:(l,k)=>folders.find(c=>c.key===k),getByParent:id=>folders.filter(c=>c.parentID===id),
        get:id=>folders.find(c=>c.id===id)},
    Items:{getAll:async()=>records,getAsync:async()=>[]},ItemTypes:{getID:()=>4},Item,Collection,
    Attachments:{importFromFile:async({file,parentItemID})=>{
        attachments.push(file);return {parentID:parentItemID,getFilePathAsync:async()=>file};
    }}};
const AsyncFunction=Object.getPrototypeOf(async function(){}).constructor;
async function test(){
    const run=new AsyncFunction("Zotero",fs.readFileSync(path,"utf8"));
    if(mode==="moved"){
        folders.push({id:4,key:"OTHER001",name:"Elsewhere",libraryID:1});
        folders[0].parentID=4;
        await assert.rejects(run(Z),/Root moved/);assert.equal(writes,0);return;
    }
    if(mode==="stale"){
        existing.tags.push("Changed");
        await assert.rejects(run(Z),/changed/);assert.equal(writes,0);return;
    }
    const result=await run(Z);
    if(mode==="cancel"){assert.equal(writes,0);assert.equal(result,"Cancelled / 已取消");return;}
    const report=JSON.parse(result);
    if(mode==="partial"){assert.match(report.status,/partial/);assert.equal(report.done.length,0);return;}
    const count=mode==="topic"?3:1;
    assert.equal(report.done.length,count);
    assert.equal(notes.length,count);
    assert.equal(attachments.length,mode==="update"?0:count);
    assert.ok(notes[0].body.includes("&lt;test&gt;"));
    assert.ok(notes.every(n=>n.body.includes("Scholar Summary · 文献简介")));
    assert.ok(notes.every(n=>n.body.includes("</p><p>测试简介。")));
    if(mode==="topic")assert.equal(folders[3].parentID,1);
    if(mode==="update"){assert.equal(existing.tags.length,5);assert.deepEqual(existing.cols,[1,2]);}
    const n=writes;
    await assert.rejects(run(Z));assert.equal(writes,n);
}
test().catch(e=>{console.error(e);process.exitCode=1;});
