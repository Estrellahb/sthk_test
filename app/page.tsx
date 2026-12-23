import * as React from "react"
import {createRoot} from "react-dom/client"

const labels = {pending:"待审", approved:"已通过", returned:"已退回"}
const accounts = {"SW-08:review":"松湾 · 审核员","SW-08:ship":"松湾 · 交付员","CJ-02:review":"澄江 · 审核员","CJ-02:ship":"澄江 · 交付员","HL-02:review":"海岭 · 审核员","HL-02:ship":"海岭 · 交付员"}
type Task = {
  job?:string,id:string, revision:number, edition:number, media:string, decision:keyof typeof labels,
  visual:string, manifest:string, unique:boolean, note:string, prompt:string,
  golden_response:string, evidence_region_or_window:string,
  cold:{lane:number,edition:number,result:string}[],
  rubric_criteria:{criterion:string,points:number}[]
}
type RecordRow = {id:string,mapping:{id:number,task:string,revision:number}[]}
type Data = {jobs:{id:string,completed:number,state:string}[],batch:string,tasks:Task[],history:RecordRow[]}
type PreviewData = {
  ready:boolean,images:number,videos:number,
  rows:{id:string,revision:number,prompt:string,status:string}[]
}

async function request(user:string,path:string,body?:object) {
  const res = await fetch("/api/"+path, {method:body?"POST":"GET",
    headers:{"X-User":user,"Content-Type":"application/json"},
    body:body?JSON.stringify(body):undefined})
  if(!res.ok) throw new Error((await res.json()).detail ?? "操作失败")
  return res
}

function Preview({user,item}:{user:string,item:Task}){
  const [src,set]=React.useState("")
  React.useEffect(()=>{
    let url="", live=true
    request(user,"media/"+item.id).then(r=>r.blob()).then(file=>{
      if(live){url=URL.createObjectURL(file);set(url)}
    }).catch(()=>live&&set("error"))
    return ()=>{live=false;if(url)URL.revokeObjectURL(url)}
  },[user,item.id])
  if(!src||src==="error")return <p>{src?"无法加载":"加载中…"}</p>
  return <figure>{item.media.endsWith(".mp4")?<video src={src} controls muted/>:<img src={src} alt="本题素材"/>}</figure>
}

function Desk({user}:{user:string}){
  const [data,set]=React.useState<Data>()
  const [key,focus]=React.useState("")
  const [chosen,choose]=React.useState<string[]>([])
  const [summary,show]=React.useState<PreviewData>()
  const [query,search]=React.useState("")
  const [filter,filterBy]=React.useState("all")
  const [page,go]=React.useState(0)
  const [msg,notice]=React.useState("")
  const [report,reportOn]=React.useState<any[]>()
  const [receipt,issued]=React.useState("")
  const [busy,lock]=React.useState(false)
  const ship=user.endsWith(":ship")
  const load=async()=>set(await (await request(user,"desk")).json())
  async function run(action:()=>Promise<unknown>){
    lock(true);notice("")
    try{await action()}catch(e){notice(String(e))}finally{lock(false)}
  }
  React.useEffect(()=>{run(load)},[])
  if(!data)return <main>{msg||"读取批次…"}</main>
  const items=data.tasks.filter(t=>[t.id,t.prompt,t.job].join(" ").toLowerCase().includes(query.toLowerCase())).filter(t=>filter==="all"||filter===t.decision)
  const shown=items.slice(page*5,page*5+5)
  const current=items.find(i=>i.id===key)||items[0]
  async function preview(){
    show(await (await request(user,"preview",{ids:chosen})).json())
  }
  async function publish(){
    await request(user,"releases",{ids:chosen})
    choose([]);show(undefined);await load();notice("已生成交付包，请在交付记录中下载。")
  }
  async function download(id:string){
    const link=document.createElement("a")
    link.href=URL.createObjectURL(await (await request(user,"releases/"+id)).blob())
    link.download="HSS_Delivery.zip";link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),5000)
  }
  function save(e:React.FormEvent<HTMLFormElement>){
    e.preventDefault()
    const body=Object.fromEntries(new FormData(e.currentTarget))
    run(async()=>{
      await request(user,"tasks/"+current.id,{revision:current.revision,...body})
      await load();notice("已保存 "+current.id)
    })
  }
  return <main>
    <div className="bar">
      <div><h1>项目 {data.batch}</h1><p className="muted">共 {data.tasks.length} 道题 · {data.tasks.filter(t=>t.decision==="approved").length} 道审核通过</p></div>
      <div className="actions"><button onClick={()=>run(load)} disabled={busy}>刷新</button>
      {ship&&<button className="primary" onClick={()=>run(preview)} disabled={busy||!chosen.length}>预览交付 · {chosen.length}</button>}</div>
    </div>
    {msg&&<div className="notice" role="status">{msg}</div>}
    {user==="SW-08:ship"&&<section style={{marginTop:18}}><article>
      <div className="bar"><h2>R-17　交付检查</h2>
        <button data-testid="incident-scan" disabled={busy} onClick={()=>run(async()=>{
          reportOn((await (await request(user,"incident/scan",{})).json()).rows)
        })}>检查本批</button>
      </div>
      {!report?<p className="muted">核对交付内容，生成本批检查报告。</p>:<>
        <p data-testid="incident-summary">保留 {report.filter(r=>r.action==="keep").length}　更新 {report.filter(r=>r.action==="update").length}　暂停 {report.filter(r=>r.action==="hold").length}</p>
        <details><summary>查看处理范围</summary>
          <div style={{maxHeight:180,overflow:"auto"}}>{report.filter(r=>r.action!=="keep"||r.repair).map(r=>
            <p key={r.id}>第 {r.id} 题 · {r.task} v{r.revision} · {r.field} · {r.action}</p>)}</div>
        </details>
        <button className="primary" style={{marginTop:12}} data-testid="incident-apply" disabled={busy} onClick={()=>run(async()=>{
          const rec=await (await request(user,"incident/apply",{})).json()
          issued(rec.id);await load();notice("已生成，请下载核对。")
        })}>确认重新生成</button>
      </>}
      {receipt&&<div className="actions"><span data-testid="incident-receipt">{receipt}</span>
        <button data-testid="incident-download" onClick={()=>run(()=>download(receipt))}>下载本批</button>
      </div>}
    </article></section>}
    {data.jobs.length>0&&<details className="jobs">
      <summary>生产任务 · {data.jobs.length} 批　 /　 R-17　{data.jobs.reduce((n,x)=>n+x.completed,0)} 题</summary>
      <div className="actions">{data.jobs.map(j=><button key={j.id} onClick={()=>{go(0);focus("");search(j.id)}}>{j.id} · {j.completed} · {j.state}</button>)}</div>
    </details>}
    <div className="grid"><div>
      <section>
        <div className="bar"><h2>生产清单</h2>
          <input type="search" aria-label="查找" placeholder="题号、任务或关键词" value={query} onChange={e=>{go(0);focus("");search(e.target.value)}}/>
          <select aria-label="审核结论" value={filter} onChange={e=>{filterBy(e.target.value);go(0);focus("")}}>
            <option value="all">全部状态</option>
            {Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}
          </select>
        </div>
        <table><thead><tr>{ship&&<th>选</th>}<th>题号</th><th>类型</th><th>冷测答对</th><th>视觉预审</th><th>审核</th></tr></thead>
          <tbody>{shown.map(t=><tr key={t.id} className={current?.id===t.id?"active":""}>
            {ship&&<td><input type="checkbox" aria-label={"选择 "+t.id} checked={chosen.includes(t.id)} onChange={e=>{
              show(undefined)
              choose(e.target.checked?[...chosen,t.id]:chosen.filter(v=>v!==t.id))
            }}/></td>}
            <td><button className="link" onClick={()=>focus(t.id)}>{t.id}</button></td>
            <td>{t.media.endsWith(".mp4")?"视频":"图片"}</td>
            <td>{t.cold.filter(a=>a.result==="correct").length} / {t.cold.length}</td>
            <td>{t.visual==="pass"?"通过":"待复核"}</td>
            <td><span className={"tag "+t.decision}>{labels[t.decision]}</span></td>
          </tr>)}</tbody>
        </table>
        <nav>
          <small>共 {items.length} 项</small>
          <button disabled={!page} onClick={()=>{go(page-1);focus(items[(page-1)*5].id)}}>上一页</button>
          <button disabled={(page+1)*5>=items.length} onClick={()=>{go(page+1);focus(items[(page+1)*5].id)}}>下一页</button>
        </nav>
      </section>
      {summary&&<section><article>
        <div className="bar"><h2>交付预览</h2><small>图片 {summary.images} · 视频 {summary.videos}</small></div>
        {summary.rows.map((r,i)=><p key={r.id}>{i+1}. {r.id} v{r.revision} · {r.status} · {r.prompt}</p>)}
        <div className="actions">
          <button className="primary" disabled={!summary.ready||busy} onClick={()=>run(publish)}>确认交付</button>
          <button onClick={()=>show(undefined)}>返回清单</button>
        </div>
      </article></section>}
      <section><div className="bar"><h2>交付记录</h2><small>{data.history.length} 个版本</small></div>
        {!data.history.length&&<p className="history muted">本批尚无交付记录</p>}
        {data.history.map(r=><div key={r.id} className="history">
          <div className="bar"><b>批单 {r.id.slice(0,8)} · {r.mapping.length} 题</b>{ship&&<button onClick={()=>run(()=>download(r.id))}>下载 ZIP</button>}</div>
          <details><summary>查看交付映射</summary><small>{r.mapping.map(m=>m.id+" → "+m.task+" v"+m.revision).join(" · ")}</small></details>
        </div>)}
      </section>
    </div>
    {current&&<section key={current.id+":"+current.revision+":"+current.decision}><article>
      <div className="bar"><h2>{current.id} · v{current.revision}</h2><span className={"tag "+current.decision}>{labels[current.decision]}</span></div>
      <Preview key={current.id} user={user} item={current}/>
      <p className="muted">{current.job} 题面版 {current.edition} · 清单 {current.manifest} · 唯一性{current.unique?"已确认":"未另签"}</p>
      <p>{current.cold.map(c=>"路"+c.lane+" "+({correct:"对",wrong:"错",timeout:"超时"}[c.result]||c.result)).join("　")}</p>
      <form onSubmit={save}>
        <label>题面<textarea name="prompt" readOnly={ship} defaultValue={current.prompt}/></label>
        <label>标答<input name="golden_response" type="text" readOnly={ship} defaultValue={current.golden_response}/></label>
        <p>证据 · {current.evidence_region_or_window}</p>
        {current.rubric_criteria.map((r,i)=><p key={i}>评分 · {r.criterion}（{r.points} 分）</p>)}
        <label>内部备注<input type="text" name="note" readOnly={ship} defaultValue={current.note}/></label>
        {!ship&&<div className="actions">
          <button disabled={busy}>保存</button>
          {(["approved","returned"] as const).map(d=><button type="button" key={d} disabled={busy} className={d==="approved"?"primary":""} onClick={()=>run(async()=>{
            await request(user,"tasks/"+current.id,{decision:d,revision:current.revision})
            await load();notice(current.id+" "+labels[d])
          })}>{d==="approved"?"通过":"退回"}</button>)}
        </div>}
      </form>
    </article></section>}
    </div>
  </main>
}

function App(){
  const [user,set]=React.useState("SW-08:review")
  return <><header><span>▤  HSS</span><strong>交付工作台</strong>
    <select aria-label="演示账户" value={user} onChange={e=>set(e.target.value)}>
    {Object.entries(accounts).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select>
  </header><Desk key={user} user={user}/></>
}
createRoot(document.getElementById("root")!).render(<App/>)
