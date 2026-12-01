import uuid,json
from graph import graph
from langgraph.types import Command
if __name__=='__main__':
    while True:
        msg=input('Customer (quit to exit): ').strip()
        if msg.lower()=='quit': break
        if not msg: continue
        config={'configurable':{'thread_id':str(uuid.uuid4())}}
        try:
            r=graph.invoke({'message':msg},config)
            if r.get('__interrupt__'):
                print(json.dumps(r['__interrupt__'][0].value['order'],indent=2)); r=graph.invoke(Command(resume=input('Owner approve? yes/no: ')),config)
            print(r['reply'])
        except Exception as e: print('Request failed:',e)
