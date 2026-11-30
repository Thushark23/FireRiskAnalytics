import csv, random
from datetime import date, timedelta
from pathlib import Path
random.seed(2026)
cities=[('Bengaluru','Karnataka'),('Mumbai','Maharashtra'),('New Delhi','Delhi'),('Chennai','Tamil Nadu'),('Hyderabad','Telangana'),('Kolkata','West Bengal')]
causes=['electrical fault','cooking','LPG/gas leak','industrial','fireworks','waste/other']
buildings=['residential','commercial','industrial','mixed use','public']
start=date(2022,1,1); rows=[]
for i in range(1000):
 c,s=cities[i%6]; d=start+timedelta(days=random.randrange(1095)); month=d.month
 season='winter' if month in (12,1,2) else 'summer' if month in (3,4,5) else 'monsoon' if month in (6,7,8,9) else 'post-monsoon'
 cause=random.choices(causes,[.31,.25,.12,.12,.06,.14])[0]; age=max(0,int(random.gauss(25,17)))
 temp=round(random.gauss(29 if season=='summer' else 25,4),1); humid=round(min(98,max(25,random.gauss(70 if season=='monsoon' else 52,14))),1)
 dist=round(random.uniform(.3,12),2); response=round(max(3,random.gauss(11+dist*1.1,3)),1)
 severity=random.choices(['minor','moderate','major','critical'],[.50,.31,.15,.04])[0]
 spread=int(severity in ('major','critical') and random.random()<.6); damage=round(max(1000,random.lognormvariate(10.7+(spread*1.2),1.1)),0)
 injuries=int(random.random()<(.10 if severity in ('major','critical') else .025)); deaths=int(injuries and random.random()<.04)
 risk='critical' if severity=='critical' else 'high' if severity=='major' else 'moderate' if cause in ('electrical fault','LPG/gas leak') else 'low'
 rows.append(dict(incident_id=f'SYN-{i+1:04}',city=c,state=s,date=d.isoformat(),month=month,year=d.year,season=season,temperature_c=temp,humidity_pct=humid,wind_speed=round(random.uniform(1,25),1),building_type=random.choice(buildings),building_age_years=age,fire_cause=cause,fire_severity=severity,response_time_min=response,fire_station_distance_km=dist,population_density=round(random.uniform(2500,30000),0),fire_spread=spread,property_damage_inr=damage,injuries=injuries,fatalities=deaths,risk_level=risk))
out=Path(__file__).resolve().parents[1]/'data'/'india_fire_incidents_synthetic.csv'; out.parent.mkdir(exist_ok=True)
with out.open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(f'Wrote {len(rows)} synthetic rows to {out}')

