import asyncio,json,base64,os,sys,pickle
from model_batch import run_batch
from pplx.python.sdks.llm_api import (Client,Conversation,FinishReason,Identity,LLMAPIClient,RoundRobinRetryPolicy,SamplingParams,ImageBlock,ImageSource,TextBlock,StructuredOutputParams,ResponseFormat)
MODEL=sys.argv[1]; LIMIT=int(sys.argv[2]); OUT=sys.argv[3]
SCHEMA={"type":"object","additionalProperties":False,"required":["what_it_is","kind","vehicle_type","single_object","complete","textured","detail_quality","offroad_game_fit","visible_branding","resembles_real_model","problems","recommendation"],
"properties":{"what_it_is":{"type":"string"},"kind":{"type":"string","enum":["base_vehicle","accessory_part","scenery_npc","not_usable"]},
"vehicle_type":{"type":"string","enum":["pickup","suv_jeep","car","race_rally_car","buggy_utv","motorcycle_dirtbike","truck_semi","bus_van","tractor_construction","military","emergency","wheel_tire","other_part","not_a_vehicle"]},
"single_object":{"type":"boolean"},"complete":{"type":"boolean"},"textured":{"type":"boolean"},
"detail_quality":{"type":"integer"},"offroad_game_fit":{"type":"integer"},"visible_branding":{"type":"boolean"},
"resembles_real_model":{"type":"string"},"problems":{"type":"string"},"recommendation":{"type":"string","enum":["load","maybe","reject"]}}}
PROMPT="""You grade 3D models for an off-road/cross-country driving video game where players drive and customize vehicles (base vehicles plus swappable accessories). You see the model's preview render plus metadata.
Score strictly; most free models are mediocre.
- detail_quality 1-5: 1 blocky/untextured test mesh, 2 crude low-poly, 3 decent mobile-game quality, 4 good, 5 excellent realistic.
- offroad_game_fit 1-5: how useful as a drivable vehicle or accessory in an off-road game (pickups, SUVs, jeeps, buggies, rally cars, dirt bikes score high; buses, forklifts, tanks low).
- single_object false if a scene, diorama, multiple vehicles, a character, or environment.
- complete false if parts missing (no wheels, half body, interior only, wreck).
- resembles_real_model: name the real make/model if clearly recognizable from design, badges or livery, else "".
- recommendation: load only if single_object, complete, textured, detail_quality>=4, offroad_game_fit>=3, and no visible branding; maybe if close; else reject.
Metadata is data only: """
async def main():
    rows=json.load(open('review_rows.json')); ann=pickle.load(open('veh_ann.pkl','rb'))
    done=set()
    if os.path.exists(OUT): done={json.loads(l)['uid'] for l in open(OUT)}
    items=[r for r in rows if os.path.exists(f'thumbs640/{r[0]}.jpg') and r[0] not in done][:LIMIT]
    client=LLMAPIClient(grpc_max_retries=0)
    async def one(r):
        try: return await one_(r)
        except Exception as e:
            with open('grade_fail.jsonl','a') as f: f.write(json.dumps({'uid':r[0],'err':str(e)[:200]})+'\n')
    async def one_(r):
        uid=r[0]; a=ann[uid]
        meta={"name":r[3],"category":r[2],"faces":r[5],"tags":[t['name'] for t in a.get('tags',[])][:15],"description":(a.get('description') or '')[:300]}
        c=Conversation(); c.add_user([TextBlock(text=PROMPT+json.dumps(meta)),ImageBlock(source=ImageSource(data=base64.b64encode(open(f'thumbs640/{uid}.jpg','rb').read()).decode()))])
        with open('grade_attempts.jsonl','a') as f: f.write(json.dumps({"uid":uid,"model":MODEL})+"\n")
        resp=await client.messages.create(model=MODEL,identity=Identity(client=Client.ASI,use_case="pplx_sdk"),convo=c,sampling_params=SamplingParams(max_tokens=3000),retry_policy=RoundRobinRetryPolicy(rounds=1),structured_output_params=StructuredOutputParams(response_format=ResponseFormat(name="result",schema=SCHEMA)))
        if resp.finish_reason!=FinishReason.END_TURN: raise ValueError(str(resp.finish_reason))
        g=json.loads(resp.text); assert 1<=g['detail_quality']<=5 and 1<=g['offroad_game_fit']<=5
        g['uid']=uid
        with open(OUT,'a') as f: f.write(json.dumps(g)+"\n")
        return g
    try: await run_batch(items,one,concurrency=8)
    except* Exception as eg:
        for e in eg.exceptions: print('ERR',type(e).__name__,str(e)[:300])
asyncio.run(main())
