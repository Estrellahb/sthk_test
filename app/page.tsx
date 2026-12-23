import * as React from 'react'
import {createRoot} from 'react-dom/client'

const roles: Record<string, string> = {
  receiver: '收货员甲', receiver2: '收货员乙', qc: '质检员甲', qc2: '质检员乙', support: '客服',
}
const sites: Record<string, string> = {east: '东仓', west: '西仓'}
const tabs = {order: '退货入库', truck: '到货预报', boxes: '可售库存'} as const
type Tab = keyof typeof tabs
type Stock = {sku: string; opening: number; available: number}
type Forecast = {
  order_id: string; package: string; sku: string; qty: number; eta: string; carrier: string; arrived: number
}
type Event = {
  id: number; at: string; actor: string; sku: string; kind: string; delta: number; package: string; reason: string
}
type Line = {sku: string; authorized: number; received: number}
const states: Record<string, string> = {line: '整行入库'}
type Order = {order_id: string; status: string; lines: Line[]; ledger: Event[]}

const icons = {
  order: 'M3 7 12 2 21 7v10l-9 5-9-5ZM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5',
  truck: 'M3 17H2V5h12v12H8M14 9h4l4 4v4h-1m-5 0h-2M8 17.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0m13 0a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
  boxes: 'M2 12h9v9H2zM13 12h9v9h-9zM7.5 2h9v8h-9zM6.5 12v3m11-3v3M12 2v3',
  warehouse: 'M2 21V8l10-6 10 6v13M6 21V10h12v11H6M6 14h12M6 18h12',
  down: 'm6 9 6 6 6-6', next: 'm9 5 7 7-7 7', previous: 'm15 5-7 7 7 7',
  search: 'M17 10A7 7 0 1 1 3 10a7 7 0 1 1 14 0m-2 5 6 6',
  list: 'M7 3H5a2 2 0 0 0-2 2v15a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1V5a2 2 0 0 0-2-2h-2M8 2h8v4H8ZM8 11h8M8 16h5',
  clock: 'M3 12a9 9 0 1 0 2-6L2 9m0-5v5h5m5-2v6l3 2',
  scan: 'M3 8V3h5m8 0h5v5m0 8v5h-5M8 21H3v-5m4-8v8m3-8v8m4-8v8m3-8v8',
  arrow: 'M5 12h14m-6-6 6 6-6 6',
}

function Icon({name, size = 19}: {name: keyof typeof icons; size?: number}) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" strokeLinecap="round"><path d={icons[name]}/></svg>
}

function Product({sku, small = false}: {sku: string; small?: boolean}) {
  const bag = sku === 'B' || sku === 'R'
  const [bg, mid, dark, light] = sku === 'R' ? ['#fce9ea','#cf4a46','#982e32','#f87972']
    : sku === 'B' ? ['#e6f0fd','#4375bf','#204c8c','#73a1e9'] : ['#f5f0e9','#b58f60','#916d4d','#dcc197']
  return <div className="product">
    <svg className={'tile' + (small ? ' small' : '')} aria-hidden="true" viewBox="0 0 48 48">
      <rect width="48" height="48" fill={bg}/>
      {bag ? <>
        <path d="M17 18v-4a7 7 0 1 1 14 0v4" stroke={dark} strokeWidth="2.7" fill="none"/>
        <path d="M12 17q0-3 3-3h19l4 3 2 20q0 2-3 2H13q-4 0-3-4z" fill={dark}/>
        <path d="M12 16q0-2 2-2h18q2 0 2 2l1.5 19q.2 3-3 3h-20q-3 0-3-3z" fill={mid}/>
        <path d="M12 16h22m-20 9h17v7q0 2-3 2H17q-3 0-3-2z" stroke={light} strokeWidth="1" fill={light}/>
        <path d="M15 26h15m-6 0v2" stroke={dark} strokeLinecap="round"/>
        <circle cx="17" cy="19" r="1.4" fill={dark}/><circle cx="29" cy="19" r="1.4" fill={dark}/>
      </> : <>
        <path d="M8 16 24 8l16 8-16 8z" fill={light}/>
        <path d="M8 16v18l16 8V24z" fill={mid}/><path d="M40 16v18l-16 8V24z" fill={dark}/>
        <path d="m15 12 16 8v6l4-2v-6l-16-8z" fill="#fff9df"/>
      </>}
    </svg>
    <div className="name"><b>{bag ? (sku === 'B' ? '蓝包' : '红包') : sku}</b>
      {bag && !small && <small>SKU {sku}</small>}</div>
  </div>
}

function Pager({total, start, move}: {total: number; start: number; move: (start: number) => void}) {
  if (total <= 10) return null
  return <div className="pager">
    {start+1}–{Math.min(start+10, total)} / {total}
    <button aria-label="上一页" disabled={!start} onClick={() => move(start-10)}><Icon name="previous" size={16}/></button>
    <button aria-label="下一页" disabled={start+10 >= total} onClick={() => move(start+10)}><Icon name="next" size={16}/></button>
  </div>
}

function StockTable({rows, open}: {rows: Stock[]; open?: () => void}) {
  const [start, move] = React.useState(0)
  return <section className="panel overview">
    <div className="panel-head"><h2><Icon name="boxes"/>可售库存</h2>
      {open ? <button className="text" onClick={open}>查看全部 <Icon name="arrow" size={16}/></button>
            : <span className="meta">共 {rows.length} 款</span>}</div>
    <div className="scroll"><table>
      <thead><tr><th>商品</th><th className="num">期初</th><th className="num">当前可售</th></tr></thead>
      <tbody>{rows.slice(start,start+10).map(l => <tr key={l.sku}>
        <td><Product sku={l.sku} small/></td>
        <td className="num">{l.opening}</td><td className="num"><b className="amount">{l.available}</b></td>
      </tr>)}</tbody>
    </table></div>
    {!rows.length && <div className="empty-row">暂无库存记录</div>}
    <Pager total={rows.length} start={start} move={move}/>
  </section>
}

type ScheduleProps = {
  rows: Forecast[]; open?: () => void; find: (id: string) => void; mark?: (parcel: string) => void; busy: boolean
}

function Schedule({rows, open, find, mark, busy}: ScheduleProps) {
  const [start, move] = React.useState(0)
  return <section className="panel schedule">
    <div className="panel-head"><h2><Icon name="truck"/>到货预报</h2>
      {open ? <button className="text" onClick={open}>全仓预报 <Icon name="arrow" size={16}/></button>
            : <span className="meta">共 {rows.length} 条</span>}</div>
    <div className="scroll"><table>
      <thead><tr>
        {!open && <th>退货单</th>}<th>包裹号</th><th>承运商</th><th>预计到仓 (UTC)</th>
        <th>商品 × 件数</th><th>状态</th>{mark && <th className="num">操作</th>}
      </tr></thead>
      <tbody>{rows.slice(start,start+10).map((p, i) => <tr key={i}>
        {!open && <td><button disabled={busy} className="text" onClick={() => find(p.order_id)}>{p.order_id}</button></td>}
        <td><b>{p.package}</b></td><td className="carrier">{p.carrier}</td><td className="eta">{p.eta.replace('T',' ').replace('Z','')}</td>
        <td>{p.sku} × {p.qty}</td>
        <td>{p.arrived ? <span className="indicator good">已到仓</span> : <span className="indicator">未到仓</span>}</td>
        {mark && <td className="num mark">{p.arrived ? '—' :
          <button className="text" disabled={busy} onClick={() => mark(p.package)}>登记到仓</button>}</td>}
      </tr>)}</tbody>
    </table></div>
    {!rows.length && <div className="empty-row">暂无到货预报</div>}
    <Pager total={rows.length} start={start} move={move}/>
  </section>
}

function History({entries}: {entries: Event[]}) {
  return <section className="panel history">
    <div className="panel-head"><h2><Icon name="clock"/>最近流水</h2><span className="meta">最多 20 条</span></div>
    {!entries.length ? <div className="blank">
      <svg aria-hidden="true" width="104" height="76" viewBox="0 0 104 76">
        <ellipse cx="52" cy="65" rx="43" ry="6" fill="#ecf3f3"/>
        <g stroke="#789a9c" strokeWidth="1.6" strokeLinejoin="round" strokeLinecap="round">
          <path fill="#deedeb" d="M21 23h25l7 7h31v32H21z"/>
          <rect fill="white" x="33" y="10" width="37" height="42" rx="3"/>
          <path d="M41 19h10m-10 7h20m-20 7h20"/>
          <path d="M14 38h45l7-5h25l-8 30H21z" fill="#eaf6f1"/>
          <path stroke="#66b495" d="M51 13V5m-4 4h8m24 10v-6m-3 3h6M12 28v-4m-2 2h4"/>
        </g>
      </svg>暂无操作记录</div>
      : <ol className="timeline">{entries.map(e => <li key={e.id}>
          <strong>{e.delta ? '可售 '+(e.delta > 0 ? '+' : '')+e.delta : '库存不变'}</strong>
          <b>{states[e.kind] || e.kind}</b> · {e.sku} {e.package && '/ '+e.package}
          <small>{e.at.replace('T',' ').replace('Z',' UTC')} · {roles[e.actor.split('-')[1]] || e.actor}</small>
          {e.reason && <small>{e.reason}</small>}
        </li>)}</ol>}
  </section>
}

function Brand() {
  return <div className="brand">
    <svg aria-hidden="true" width="34" height="34" viewBox="0 0 34 34">
      <path d="M17 1 32 9 17 17 2 9z" fill="#b6f29e"/>
      <path d="M2 12 15.5 19.2V33L2 25.6z" fill="#6ddab1"/>
      <path d="M32 12 18.5 19.2V33L32 25.6z" fill="#28af93"/>
      <path d="M18 8h-5l-2-1m2 1-1 2m1-2 5 0q5 0 5 2t-5 2h-1" fill="none" stroke="#112f34" strokeWidth="1.65" strokeLinecap="round"/>
    </svg>回仓
  </div>
}

function Desk() {
  const [user, login] = React.useState(sessionStorage.user || 'east-receiver')
  const [tab, navigate] = React.useState<Tab>('order')
  const [changes, enable] = React.useState(false)
  React.useEffect(() => {
    fetch('/api/modules').then(r => r.ok && r.json()).then(m => enable(!!m.changes)).catch(() => enable(false))
  }, [])
  return <>
    <header>
      <div className="frame">
        <Brand/>
        <nav aria-label="工作区">
          {(Object.keys(tabs) as Tab[]).map(k =>
            <button key={k} aria-current={tab === k ? 'page' : undefined} onClick={() => navigate(k)}>
              <Icon name={k} size={17}/>{tabs[k]}
            </button>)}
          {changes && <a href={'/changes?user='+encodeURIComponent(user)}>工作区扩展</a>}
        </nav>
        <div className="account">
          <Icon name="warehouse" size={17}/>
          <select aria-label="演示账户" value={user} onChange={e => {
            sessionStorage.user = e.target.value
            login(e.target.value)
          }}>
            {Object.keys(sites).map(site => <optgroup label={sites[site]} key={site}>
              {Object.keys(roles).map(role => <option value={site+'-'+role} key={role}>
                {sites[site]} · {roles[role]}
              </option>)}
            </optgroup>)}
          </select>
          <Icon name="down" size={15}/>
        </div>
      </div>
    </header>
    <Workspace key={user} user={user} tab={tab} navigate={navigate}/>
  </>
}


type WorkspaceProps = {user: string; tab: Tab; navigate: (tab: Tab) => void}
type Payload = Record<string, string | number>

function Workspace({user, tab, navigate}: WorkspaceProps) {
  const store = 'order:'+user.split('-')[0]
  const [draft, select] = React.useState(sessionStorage.getItem(store) || 'R17')
  const [order, show] = React.useState<Order>()
  const [stock, count] = React.useState<Stock[]>([])
  const [packages, list] = React.useState<Forecast[]>([])
  const [error, warn] = React.useState('')
  const [message, note] = React.useState('')
  const [busy, wait] = React.useState(true)
  const receiving = user.includes('receiver')
  const id = order?.order_id
  const parcels = packages.filter(p => p.order_id === id)
  const goods = stock.filter(s => order?.lines.some(l => l.sku === s.sku))
  const authorized = order?.lines.reduce((n, l) => n+l.authorized, 0) || 0
  const received = order?.lines.reduce((n, l) => n+l.received, 0) || 0

  async function api(path: string, body?: Payload) {
    const res = await fetch('/api/'+path, {
      method: body ? 'POST' : 'GET', headers: {'X-User': user, 'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    })
    const data = await res.json()
    if (!res.ok) throw Error(typeof data.detail === 'string' ? data.detail : '参数错误，请核对')
    return data
  }

  async function load(target?: string) {
    const [inventory, schedule] = await Promise.all([api('stock'), api('forecasts')])
    count(inventory)
    list(schedule)
    if (target) {
      const detail = await api('orders/'+encodeURIComponent(target))
      show(detail)
      sessionStorage.setItem(store, target)
    }
  }

  async function find(target: string) {
    wait(true)
    warn('')
    note('')
    select(target)
    navigate('order')
    show(undefined)
    try {
      if (!target) throw Error('请输入退货单号')
      await load(target)
    } catch (e) {
      warn((e as Error).message)
    } finally {
      wait(false)
    }
  }

  React.useEffect(() => { void find(draft) }, [])
  React.useEffect(() => { window.scrollTo(0, 0) }, [tab])

  async function post(path: string, body: Payload, success: string) {
    wait(true)
    warn('')
    note('')
    let confirmed = false
    try {
      await api(path, body)
      confirmed = true
      note(success)
    } catch (e) {
      warn((e as Error).message)
    }
    try {
      await load(id)
    } catch {
      show(undefined)
      warn(current => current+' 数据刷新失败，请重新查单。')
    } finally {
      wait(false)
    }
    return confirmed
  }

  function mark(parcel: string) {
    void post('arrivals', {package: parcel}, '包裹 '+parcel+' 已登记到仓，库存不变。')
  }

  const actions = {find, busy, mark: receiving ? mark : undefined}
  return <main className="frame">
    <div className="tools">
      <h1>{tab === 'order' && order ? <>
        退货单 <strong>{id}</strong>
        {order.status === 'closed' ? <span className="indicator good">已结单</span>
          : received ? <span className="indicator info">处理中</span> : <span className="indicator warn">待收货</span>}
      </> : tabs[tab]}</h1>
      <form className="search" onSubmit={e => {e.preventDefault(); void find(draft.trim().toUpperCase())}}>
        <label><Icon name="search"/><input aria-label="退货单" placeholder="输入退货单号" value={draft}
          onChange={e => select(e.target.value)}/></label>
        <button className="primary" disabled={busy}>查单</button>
      </form>
    </div>
    <div role="alert">{error}</div>
    <div role="status">{message}</div>
    {tab === 'boxes' && <StockTable rows={stock}/>}
    {tab === 'truck' && <Schedule {...actions} rows={packages}/>}
    {tab === 'order' && order && <div className="workspace" key={id}>
      <div className="stack">
        <section className="panel">
          <div className="panel-head">
            <h2><Icon name="order"/>退货明细</h2>
            <div className="steps"><meter aria-label="收货进度" max={authorized} value={received}/>
              <span>已收 <strong>{received} / {authorized}</strong> 件</span></div>
          </div>
          <div className="scroll"><table>
            <thead><tr>
              <th>商品</th><th>授权数</th><th>已收数</th><th className="num">入库状态</th>
            </tr></thead>
            <tbody>{order.lines.map(l => <tr key={l.sku}>
              <td><Product sku={l.sku}/></td>
              <td>{l.authorized}</td><td>{l.received}</td>
              <td className="num">{l.received
                ? <span className="indicator good">已入库</span>
                : receiving ? <button className="secondary" disabled={busy} onClick={() =>
                    post('receive-line', {order_id: order.order_id, sku: l.sku}, l.sku+' 已入库 '+l.authorized+' 件')
                  }>整行入库</button> : <span className="indicator">待入库</span>}</td>
            </tr>)}</tbody>
          </table></div>
        </section>
        <Schedule {...actions} rows={parcels} open={() => navigate('truck')}/>
      </div>
      <div className="stack">
        <StockTable rows={goods} open={() => navigate('boxes')}/>
        <History entries={order.ledger}/>
      </div>
    </div>}
  </main>
}

createRoot(document.getElementById('root')!).render(<Desk/>)

