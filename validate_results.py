"""Independent post-run validation of exported routes, objectives and archives."""
import json,csv,math
from pathlib import Path
from shapely.geometry import LineString,Polygon
from model import Model, exposure
from generate import generate
from main import hypervolume, diversity

def main():
    data=json.loads(Path('results/fronts.json').read_text()); count=0
    rows={(int(r['N']),r['algorithm'],int(r['seed'])):r for r in csv.DictReader(open('results/replicas.csv',encoding='utf-8'))}
    for n,item in data.items():
        n=int(n); m=Model.load(f'datasets/N{n}.json'); assert json.loads(json.dumps(generate(n)))==m.data
        norm=item['normalization']
        for method,value in item['methods'].items():
            for run in value['runs']:
                front=run['front']; objectives=[s['objectives'] for s in front]; assert len({tuple(x) for x in objectives})==len(front)
                for i,x in enumerate(objectives):
                    assert not any(i!=j and all(a<=b for a,b in zip(y,x)) and any(a<b for a,b in zip(y,x)) for j,y in enumerate(objectives))
                normalized=[tuple((x-a)/b for x,a,b in zip(s['objectives'],norm['min'],norm['span'])) for s in front]
                row=rows[n,method,run['seed']]; assert math.isclose(hypervolume(normalized),float(row['hypervolume'])); assert math.isclose(diversity(normalized),float(row['diversity']))
                for s in front:
                    route=s['route']; charges=s['charges']; assert route[0]==route[-1]==0 and sorted(route[1:-1])==list(range(1,n+1)); assert [v for v in route if v in charges]==charges and set(charges)<=m.stations
                    d=r=0.; battery=m.capacity
                    for a,b in zip(route,route[1:]):
                        for x,y in zip(m.paths[a][b],m.paths[a][b][1:]):
                            line=LineString([x,y]); assert all(not line.intersects(Polygon(p)) for p in m.polygons)
                            length=math.dist(x,y); d+=length; r+=.03*length+sum(z['weight']*exposure(x,y,z['center'],z['radius']) for z in m.data['sensitive']); battery-=length+m.data['wind_x']*(y[0]-x[0]); assert battery>=-1e-7
                        if b in charges: battery=m.capacity
                    assert math.isclose(d,s['objectives'][0],abs_tol=1e-7); assert math.isclose(r,s['objectives'][1],abs_tol=1e-7); assert len(charges)==s['objectives'][2]; count+=1
    assert len(rows)==60
    print(f'Validated {count} exported routes from {len(rows)} replicas; geometry checked using Shapely; objectives and metrics recomputed.')
if __name__=='__main__': main()
