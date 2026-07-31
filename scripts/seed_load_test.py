import os,random
from datetime import UTC,datetime,timedelta
from uuid import uuid4
import psycopg
url=os.getenv("DATABASE_URL","postgresql://wardrobe:wardrobe@localhost:5432/wardrobe")
with psycopg.connect(url) as c:
    c.execute("delete from users where oidc_subject=%s",("load-test",));user=uuid4();c.execute("insert into users(id,oidc_subject,email) values(%s,%s,%s)",(user,"load-test","load@local.invalid"));items=[]
    for n in range(500):
        item=uuid4();items.append(item);c.execute("insert into clothing_items(id,user_id,name,category,color,seasonality,is_archived) values(%s,%s,%s,%s,%s,%s,false)",(item,user,f"Item {n}",random.choice(["tops","bottoms","outerwear","shoes"]),"black","all_season"))
    for n in range(5000):
        item=random.choice(items);c.execute("insert into wear_events(id,user_id,item_id,worn_at,idempotency_key,source) values(%s,%s,%s,%s,%s,'seed')",(uuid4(),user,item,datetime.now(UTC)-timedelta(days=random.randrange(365)),f"seed-{n}"))
