"""Deterministic synthetic maps; N excludes hub. Stations share delivery locations."""
import json, random
from pathlib import Path
from shapely.geometry import Point, Polygon

def generate(n):
    rng=random.Random(90210+n)
    polygons=[[(20,28),(33,28),(33,48),(20,48)],[(53,12),(69,12),(69,27),(53,27)],[(58,58),(75,58),(75,74),(58,74)]]
    points=[]
    while len(points)<n:
        p=(rng.randint(5,95),rng.randint(5,95))
        if p==(48,48) or p in points or any(Polygon(q).buffer(1).covers(Point(p)) for q in polygons): continue
        points.append(p)
    # Most deliveries have a charger; a subset forces battery-aware routing.
    return {'name':f'N{n}','seed':90210+n,'map_size':[100,100],'hub':{'xy':[48,48]},'destinations':[{'id':i,'xy':p,'recharge':i%4!=0} for i,p in enumerate(points,1)],'no_fly':polygons,'sensitive':[{'center':[18,68],'radius':17,'weight':1.4},{'center':[49,43],'radius':15,'weight':2.0},{'center':[83,35],'radius':13,'weight':1.8}],'battery_capacity':190,'wind_x':0.15}

if __name__=='__main__':
    Path('datasets').mkdir(exist_ok=True)
    for n in (10,15,20,25):
        Path(f'datasets/N{n}.json').write_text(json.dumps(generate(n),indent=2),encoding='utf-8')
