import argparse,asyncio,math,statistics,time
from uuid import uuid4
import httpx
async def timed(client:httpx.AsyncClient,method:str,path:str,headers:dict[str,str])->float:
    started=time.perf_counter();response=await client.request(method,path,headers=headers);response.raise_for_status();return (time.perf_counter()-started)*1000
def stats(values:list[float])->dict[str,float]:
    ordered=sorted(values);index=max(0,math.ceil(len(ordered)*.95)-1);return {"requests":float(len(values)),"mean_ms":round(statistics.mean(values),1),"p95_ms":round(ordered[index],1),"max_ms":round(max(values),1)}
async def bench_get(client:httpx.AsyncClient,path:str,requests:int,concurrency:int)->dict[str,float]:
    sem=asyncio.Semaphore(concurrency);headers={"X-Dev-User":"load-test"}
    async def one():
        async with sem:return await timed(client,"GET",path,headers)
    return stats(await asyncio.gather(*(one() for _ in range(requests))))
async def bench_wears(client:httpx.AsyncClient,requests:int,concurrency:int)->dict[str,float]:
    items=(await client.get("/api/items",headers={"X-Dev-User":"load-test"})).json();selected=items[:requests]
    if len(selected)<requests:raise RuntimeError(f"need {requests} seeded items, found {len(selected)}")
    sem=asyncio.Semaphore(concurrency)
    async def one(item:dict[str,object]):
        async with sem:return await timed(client,"POST",f"/api/wear-events/items/{item['id']}",{"X-Dev-User":"load-test","Idempotency-Key":str(uuid4())})
    return stats(await asyncio.gather(*(one(item) for item in selected)))
async def main():
    p=argparse.ArgumentParser();p.add_argument("--base-url",default="http://localhost:8000");p.add_argument("--requests",type=int,default=200);p.add_argument("--concurrency",type=int,default=20);a=p.parse_args()
    async with httpx.AsyncClient(base_url=a.base_url,timeout=20) as client:
        cases=[("GET /api/items",await bench_get(client,"/api/items",a.requests,a.concurrency),300),("POST /api/wear-events",await bench_wears(client,a.requests,a.concurrency),300),("GET /api/insights",await bench_get(client,"/api/insights?days=90",a.requests,a.concurrency),500)]
    for name,result,target in cases:print(name,result,"target_p95_ms",target);assert result["p95_ms"]<target
if __name__=="__main__":asyncio.run(main())
