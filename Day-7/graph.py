import os
from typing import Literal, TypedDict
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from tools import ROOT, catalogue, quote, save_order, CAKES
load_dotenv(ROOT/'.env')
class Order(BaseModel):
    name:str=''; phone:str=''; email:str=''; item:str=''; qty:int=Field(default=1,ge=1); weight_kg:float=Field(default=1,gt=0); date:str=''; time:str=''; eggless:bool=False; delivery:Literal['pickup','delivery']='pickup'; address:str=''; occasion:str=''; message:str=''; design:str=''; flavour:str=''; shape:str=''
class Request(BaseModel):
    intent:Literal['order','question']; order:Order=Field(default_factory=Order)
class State(TypedDict,total=False):
    message:str; order:dict; reply:str; route:str; approved:bool

def model(): return ChatGroq(model=os.getenv('GROQ_MODEL','openai/gpt-oss-120b'),temperature=0,max_retries=2)
def supervisor(s):
    r=model().with_structured_output(Request).invoke('Classify and extract the customer request. Never invent customer details. Use exact catalogue names. Cake weight is per cake. Default quantity and weight are 1. Catalogue: '+str(catalogue())+'\nCustomer: '+s['message'])
    return {'route':r.intent,'order':r.order.model_dump()}
def support(s):
    return {'reply':model().invoke('Answer bakery questions using only this catalogue and policy: pickup free, delivery Rs 50, owner approval required. Do not claim an order was placed. '+str(catalogue())+'\nQuestion: '+s['message']).content}
def sales(s):
    o=s['order']; missing=[k for k in ('name','item','date') if not o[k]]
    if o['delivery']=='delivery': missing += [k for k in ('address','phone') if not o[k]]
    if missing: return {'route':'stop','reply':'Please resend your order including: '+', '.join(missing)}
    return {'route':'inventory'}
def inventory(s):
    try: return {'order':quote(s['order']),'route':'approval'}
    except ValueError as e: return {'route':'stop','reply':str(e)}
def approval(s): return {'approved':str(interrupt({'order':s['order']})).lower().strip() in ('yes','y')}
def operations(s):
    save_order(s['order']); return {'reply':'Confirmed: '+s['order']['id']+' | Rs '+str(s['order']['total'])}
def decline(s): return {'reply':'Order declined. No stock or payment changed.'}
b=StateGraph(State)
for name,fn in [('supervisor',supervisor),('support',support),('sales',sales),('inventory',inventory),('approval',approval),('operations',operations),('decline',decline)]: b.add_node(name,fn)
b.add_edge(START,'supervisor'); b.add_conditional_edges('supervisor',lambda s:s['route'],{'order':'sales','question':'support'}); b.add_conditional_edges('sales',lambda s:s['route'],{'stop':END,'inventory':'inventory'}); b.add_conditional_edges('inventory',lambda s:s['route'],{'stop':END,'approval':'approval'}); b.add_conditional_edges('approval',lambda s:s['approved'],{True:'operations',False:'decline'})
for n in ['support','operations','decline']: b.add_edge(n,END)
def build_graph(): return b.compile(checkpointer=InMemorySaver())
graph=build_graph()
