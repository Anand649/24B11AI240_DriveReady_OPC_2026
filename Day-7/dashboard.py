import streamlit as st, uuid,json
from tools import catalogue,orders,db,update_order,invoice
from graph import build_graph
from langgraph.types import Command
st.set_page_config(page_title='Bakery AI',layout='wide'); st.title('Bakery AI Management')
if 'graph' not in st.session_state: st.session_state.graph=build_graph()
g=st.session_state.graph
chat,admin,stock=st.tabs(['AI orders','Owner dashboard','Inventory'])
with chat:
    msg=st.text_area('Customer request')
    if st.button('Process request',disabled=bool(st.session_state.get('pending'))):
        try:
            cfg={'configurable':{'thread_id':str(uuid.uuid4())}}; r=g.invoke({'message':msg},cfg)
            if r.get('__interrupt__'): st.session_state.pending=r['__interrupt__'][0].value['order']; st.session_state.cfg=cfg
            else: st.write(r['reply'])
        except Exception as e: st.error(str(e))
    if st.session_state.get('pending'):
        st.json(st.session_state.pending)
        a,b=st.columns(2)
        decision='yes' if a.button('Owner approve') else 'no' if b.button('Reject') else None
        if decision:
            try: st.success(g.invoke(Command(resume=decision),st.session_state.cfg)['reply'])
            except Exception as e: st.error(str(e))
            st.session_state.pending=None
with admin:
    rows=orders(); st.metric('Confirmed order value (INR)',sum(r['total'] for r in rows)); st.metric('Orders',len(rows)); st.dataframe([{k:v for k,v in r.items() if k!='payload'} for r in rows])
    if rows:
        id=st.selectbox('Order ID',[r['id'] for r in rows]); r=next(r for r in rows if r['id']==id); o=json.loads(r['payload']); st.json(o)
        statuses=['Confirmed','Preparing','Ready','Delivered']; status=st.selectbox('Status',statuses,index=statuses.index(r['status'])); paid=st.number_input('Total received INR',min_value=0.,max_value=float(r['total']),value=float(o.get('paid',0))); method=st.selectbox('Payment method',['Cash','UPI','Card'])
        if st.button('Save order changes'): update_order(id,status,paid,method); st.rerun()
        st.download_button('Download receipt',invoice(dict(o,id=id,status=r['status'])),file_name=id+'.txt')
with stock:
    items=catalogue(); st.dataframe(items); st.write('Low stock:',[p['item'] for p in items if p['stock']<=5]); item=st.selectbox('Product',[p['item'] for p in items]); p=next(p for p in items if p['item']==item); price=st.number_input('Unit price INR',min_value=1,value=p['price']); qty=st.number_input('Available stock (kg for cakes)',min_value=0.,value=float(p['stock']))
    if st.button('Update inventory'):
        with db() as c: c.execute('UPDATE products SET price=?,stock=? WHERE item=?',(price,qty,item))
        st.rerun()
