"""Geometry, directed visibility graph and battery-constrained tour evaluation."""
from dataclasses import dataclass
from math import hypot, sqrt, inf, isfinite
import heapq, json
from shapely.geometry import Polygon, Point
EPS = 1e-8

def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def on_segment(a,b,c):
    return abs(cross(a,b,c)) <= EPS and all(min(a[i],b[i])-EPS <= c[i] <= max(a[i],b[i])+EPS for i in (0,1))

def intersects(a,b,c,d):
    """Closed segments: crossing, endpoint touch and collinear overlap."""
    x,y,z,t = cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
    if ((x>EPS and y< -EPS) or (x< -EPS and y>EPS)) and ((z>EPS and t< -EPS) or (z< -EPS and t>EPS)):
        return True
    return on_segment(a,b,c) or on_segment(a,b,d) or on_segment(c,d,a) or on_segment(c,d,b)

def visible(a,b,polygons):
    for p in polygons:
        if any(intersects(a,b,c,d) for c,d in zip(p,p[1:]+p[:1])):
            return False
        if Polygon(p).covers(Point(a)) or Polygon(p).covers(Point(b)):
            return False
    return True

def exposure(a,b,c,r):
    """Length of a segment inside a disk (quadratic clipping)."""
    dx,dy=b[0]-a[0],b[1]-a[1]; x,y=a[0]-c[0],a[1]-c[1]
    A=dx*dx+dy*dy
    if A <= EPS: return 0.0
    B=2*(x*dx+y*dy); C=x*x+y*y-r*r; disc=B*B-4*A*C
    if disc<=0: return 0.0
    low,high=(-B-sqrt(disc))/(2*A),(-B+sqrt(disc))/(2*A)
    return sqrt(A)*max(0.0,min(1.0,high)-max(0.0,low))

@dataclass(frozen=True)
class Solution:
    route: tuple
    charges: tuple
    objectives: tuple

def dominates(a,b):
    return all(x<=y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))

def insert(front,s):
    if any(dominates(t.objectives,s.objectives) or t.objectives == s.objectives for t in front): return False
    front[:]=[t for t in front if not dominates(s.objectives,t.objectives)]
    front.append(s); return True

class Model:
    def __init__(self,data):
        self.data=data; self.points=[tuple(data['hub']['xy'])]+[tuple(d['xy']) for d in data['destinations']]
        self.n=len(self.points)-1; self.capacity=float(data['battery_capacity']); self.stations={i for i,d in enumerate(data['destinations'],1) if d['recharge']}
        self.polygons=[[tuple(v) for v in p] for p in data['no_fly']]
        if not isfinite(self.capacity) or self.capacity<=0 or len(set(self.points))!=len(self.points) or self.n<1: raise ValueError('Invalid capacity, duplicate points or empty instance')
        if any(len(p)!=2 or not all(isfinite(x) for x in p) for p in self.points): raise ValueError('Invalid coordinates')
        if any(not isfinite(z['radius']) or not isfinite(z['weight']) or z['radius']<=0 or z['weight']<0 or len(z['center'])!=2 or not all(isfinite(x) for x in z['center']) for z in data['sensitive']): raise ValueError('Invalid sensitive zone')
        vertices=list(self.points)
        for p in self.polygons:
            poly=Polygon(p)
            if not poly.is_valid or poly.area<=0: raise ValueError('Invalid polygon')
            if any(poly.covers(Point(v)) for v in self.points): raise ValueError('Hub/destination inside no-fly')
            # Offset corners keep flight segments strictly outside restricted boundaries.
            buffered=poly.buffer(0.25,join_style=2)
            vertices.extend(tuple(v) for v in list(buffered.exterior.coords)[:-1] if not any(Polygon(q).covers(Point(v)) for q in self.polygons))
        graph=[[] for _ in vertices]
        wind=data.get('wind_x',0.15)
        if not isfinite(wind) or abs(wind)>=1: raise ValueError('wind_x must have magnitude below 1')
        for i,a in enumerate(vertices):
            for j in range(i+1,len(vertices)):
                b=vertices[j]
                if not visible(a,b,self.polygons): continue
                d=hypot(a[0]-b[0],a[1]-b[1]); r=0.03*d+sum(z['weight']*exposure(a,b,z['center'],z['radius']) for z in data['sensitive'])
                e=d+wind*(b[0]-a[0]); er=d+wind*(a[0]-b[0])
                graph[i].append((j,(d,r,e))); graph[j].append((i,(d,r,er)))
        self.weights=[]; self.paths=[]
        # Shared abstraction: one shortest-distance visibility path for each directed pair.
        for source in range(self.n+1):
            ds=[inf]*len(vertices); ds[source]=0.; prev=[None]*len(vertices); q=[(0.,source)]
            while q:
                dist,u=heapq.heappop(q)
                if dist>ds[u]+EPS: continue
                for v,w in graph[u]:
                    nd=dist+w[0]
                    if nd<ds[v]-EPS: ds[v]=nd; prev[v]=(u,w); heapq.heappush(q,(nd,v))
            row=[]; paths=[]
            for target in range(self.n+1):
                if ds[target]==inf: raise ValueError('Disconnected visibility graph')
                v=target; path=[v]; total=[0.,0.,0.]
                while v!=source:
                    u,w=prev[v]; total=[a+b for a,b in zip(total,w)]; v=u; path.append(v)
                row.append(tuple(total)); paths.append(tuple(vertices[i] for i in reversed(path)))
            self.weights.append(row); self.paths.append(paths)
        self.minimum=[tuple(min(self.weights[i][j][k] for j in range(self.n+1) if j!=i) for k in range(3)) for i in range(self.n+1)]

    @classmethod
    def load(cls,path):
        with open(path,encoding='utf-8') as f: return cls(json.load(f))

    def evaluate(self,order):
        """Minimum recharge count for a fixed order: farthest reachable station.
        Recharge restores full capacity, is allowed only at selected delivery vertices.
        """
        order=tuple(order)
        if sorted(order)!=list(range(1,self.n+1)): return None
        route=(0,*order,0); cumulative=[0.]; d=r=0.
        for a,b in zip(route,route[1:]):
            w=self.weights[a][b]; d+=w[0]; r+=w[1]; cumulative.append(cumulative[-1]+w[2])
        last=0; charges=[]; candidates=[i for i,v in enumerate(route[1:-1],1) if v in self.stations]
        while cumulative[-1]-cumulative[last]>self.capacity+EPS:
            reachable=[i for i in candidates if i>last and cumulative[i]-cumulative[last]<=self.capacity+EPS]
            if not reachable: return None
            last=reachable[-1]; charges.append(route[last])
        return Solution(route,tuple(charges),(round(d,8),round(r,8),len(charges)))

    def validate(self,s):
        if len(s.route)!=self.n+2 or s.route[0]!=0 or s.route[-1]!=0 or sorted(s.route[1:-1])!=list(range(1,self.n+1)): return False
        battery=self.capacity
        if tuple(v for v in s.route if v in s.charges)!=s.charges or not set(s.charges)<=self.stations: return False
        d=r=0.
        for a,b in zip(s.route,s.route[1:]):
            w=self.weights[a][b]; battery-=w[2]; d+=w[0]; r+=w[1]
            if battery< -EPS or not all(visible(x,y,self.polygons) for x,y in zip(self.paths[a][b],self.paths[a][b][1:])): return False
            if b in s.charges: battery=self.capacity
        return abs(d-s.objectives[0])<=EPS and abs(r-s.objectives[1])<=EPS and len(s.charges)==s.objectives[2]
