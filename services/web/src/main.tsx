import React, {useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,Button,Card,Text,Spinner,Field,Input,Select,MessageBar,MessageBarBody,TabList,Tab,makeStyles,Avatar} from '@fluentui/react-components'
import {ArrowSwap20Regular,Home20Regular,History20Regular,Person20Regular,Shield20Regular} from '@fluentui/react-icons'

type Account={account_id:string,name:string,balance:string,currency:string,synthetic:boolean}
type Transaction={event_id?:string,transfer_id:string,amount:string,status:string,synthetic:boolean}

const useStyles=makeStyles({
  shell:{minHeight:'100vh',background:'#f5f7fb',color:'#172033'},
  top:{height:'72px',background:'#fff',borderBottom:'1px solid #e5e9f0',display:'flex',alignItems:'center',justifyContent:'space-between',padding:'0 32px'},
  brand:{display:'flex',alignItems:'center',gap:'12px',fontWeight:700,fontSize:'18px'},
  mark:{width:'36px',height:'36px',borderRadius:'10px',background:'#2563eb',color:'white',display:'grid',placeItems:'center'},
  layout:{display:'grid',gridTemplateColumns:'220px 1fr',minHeight:'calc(100vh - 72px)','@media(max-width:760px)':{gridTemplateColumns:'1fr'}},
  side:{background:'#fff',borderRight:'1px solid #e5e9f0',padding:'24px 16px','@media(max-width:760px)':{display:'none'}},
  nav:{display:'flex',flexDirection:'column',gap:'6px'},
  navItem:{height:'44px',display:'flex',alignItems:'center',gap:'12px',padding:'0 12px',borderRadius:'8px'},
  active:{background:'#eef4ff',color:'#1d4ed8',fontWeight:600},
  main:{padding:'32px',maxWidth:'1120px',width:'100%',boxSizing:'border-box',margin:'0 auto'},
  heading:{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:'20px'},
  grid:{display:'grid',gridTemplateColumns:'repeat(3,minmax(0,1fr))',gap:'16px','@media(max-width:760px)':{gridTemplateColumns:'1fr'}},
  account:{padding:'20px',minHeight:'120px'},
  balance:{fontSize:'28px',fontWeight:700,marginTop:'12px'},
  lower:{display:'grid',gridTemplateColumns:'1.4fr 1fr',gap:'16px',marginTop:'16px','@media(max-width:760px)':{gridTemplateColumns:'1fr'}},
  panel:{padding:'20px'},
  row:{display:'grid',gridTemplateColumns:'1fr 1fr',gap:'12px','@media(max-width:760px)':{gridTemplateColumns:'1fr'}},
  actions:{display:'flex',justifyContent:'flexEnd',marginTop:'16px'},
  demo:{color:'#64748b',fontSize:'12px'},
})

function App(){
 const s=useStyles(); const [accounts,setAccounts]=useState<Account[]>([]); const [transactions,setTransactions]=useState<Transaction[]>([])
 const [source,setSource]=useState('demo-checking'); const [dest,setDest]=useState('demo-savings'); const [amount,setAmount]=useState('25.00')
 const [loading,setLoading]=useState(true); const [message,setMessage]=useState(''); const [error,setError]=useState('')
 async function load(){
  setLoading(true); setError('')
  try{
   const [a,t]=await Promise.all([fetch('/api/accounts'),fetch('/api/transactions')])
   setAccounts((await a.json()).items||[]); setTransactions((await t.json()).items||[])
  }catch(e){setError('Live APIs are unavailable. Confirm the local banking services are running.')}finally{setLoading(false)}
 }
 useEffect(()=>{load()},[])
 async function transfer(){
  setMessage(''); setError('')
  try{
   const r=await fetch('/api/transfers',{method:'POST',headers:{'Content-Type':'application/json','Idempotency-Key':crypto.randomUUID(),'X-Correlation-ID':'ui-demo'},body:JSON.stringify({source_account_id:source,destination_account_id:dest,amount:Number(amount),description:'Synthetic UI transfer'})})
   const data=await r.json()
   if(!r.ok) throw new Error(data.detail||'Transfer rejected')
   setMessage(`Synthetic transfer ${data.status}. Transfer ID: ${data.transfer_id}`)
   await load()
  }catch(e){setError(e instanceof Error?e.message:'Transfer failed')}
 }
 return <FluentProvider theme={webLightTheme}><div className={s.shell}>
  <header className={s.top}><div className={s.brand}><div className={s.mark}>N</div>Digital Banking System Mouda</div><Avatar name="Banking Demo" color="brand" /></header>
  <div className={s.layout}>
   <aside className={s.side}><nav className={s.nav}>
    <div className={`${s.navItem} ${s.active}`}><Home20Regular/>Overview</div><div className={s.navItem}><ArrowSwap20Regular/>Transfers</div><div className={s.navItem}><History20Regular/>Activity</div><div className={s.navItem}><Person20Regular/>Profile</div><div className={s.navItem}><Shield20Regular/>Operations</div>
   </nav></aside>
   <main className={s.main}>
    <div className={s.heading}><div><Text size={600} weight="semibold">Good morning, Mouda</Text><div className={s.demo}>Synthetic portfolio lab • no real financial data</div></div><Button appearance="primary" icon={<ArrowSwap20Regular/>} onClick={()=>document.getElementById('transfer')?.scrollIntoView()}>Transfer money</Button></div>
    {error&&<MessageBar intent="error"><MessageBarBody>{error}</MessageBarBody></MessageBar>}
    {loading?<Spinner label="Loading live data"/>:<><div className={s.grid}>{accounts.map(a=><Card className={s.account} key={a.account_id}><Text weight="semibold">{a.name}</Text><div className={s.balance}>${Number(a.balance).toLocaleString(undefined,{minimumFractionDigits:2})}</div><Text size={200}>{a.account_id} • {a.currency}</Text></Card>)}</div>
    <div className={s.lower}>
     <Card className={s.panel} id="transfer"><Text weight="semibold" size={400}>New transfer</Text>{message&&<MessageBar intent="success"><MessageBarBody>{message}</MessageBarBody></MessageBar>}<div style={{marginTop:'16px'}}><div className={s.row}><Field label="From"><Select value={source} onChange={(_,d)=>setSource(d.value)}>{accounts.map(a=><option key={a.account_id} value={a.account_id}>{a.name}</option>)}</Select></Field><Field label="To"><Select value={dest} onChange={(_,d)=>setDest(d.value)}>{accounts.map(a=><option key={a.account_id} value={a.account_id}>{a.name}</option>)}</Select></Field></div><Field label="Amount (USD)" style={{marginTop:'12px'}}><Input value={amount} type="number" onChange={(_,d)=>setAmount(d.value)} /></Field><div className={s.actions}><Button appearance="primary" onClick={transfer}>Review synthetic transfer</Button></div></div></Card>
     <Card className={s.panel}><Text weight="semibold" size={400}>Recent activity</Text><div style={{marginTop:'12px',display:'flex',flexDirection:'column',gap:'10px'}}>{transactions.length?transactions.slice(-5).reverse().map(t=><div key={t.event_id||t.transfer_id} style={{display:'flex',justifyContent:'space-between'}}><Text>Ledger transfer</Text><Text weight="semibold">${Number(t.amount).toFixed(2)}</Text></div>):<Text size={200}>No ledger activity yet</Text>}</div></Card>
    </div></>}
   </main>
  </div>
 </div></FluentProvider>
}
createRoot(document.getElementById('root')!).render(<App/>)
