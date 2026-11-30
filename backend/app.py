from pathlib import Path
import json, numpy as np, pandas as pd
from scipy.stats import skew, kurtosis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

BASE=Path(__file__).resolve().parents[1]; CSV=BASE/'data'/'india_fire_incidents_synthetic.csv'
if not CSV.exists():
 import subprocess,sys; subprocess.run([sys.executable,str(BASE/'backend'/'generate_data.py')],check=True)
df=pd.read_csv(CSV)
app=FastAPI(title='Synthetic India Fire Risk Analysis')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173','http://localhost:4173','http://127.0.0.1:4173','https://fire-risk-analytics-edyj.vercel.app/'],allow_methods=['*'],allow_headers=['*'])
def clean(x):
 if isinstance(x,dict): return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)): return [clean(v) for v in x]
 if isinstance(x,(np.integer,)): return int(x)
 if isinstance(x,(np.floating,)): return None if not np.isfinite(x) else float(x)
 return x
@app.get('/api/health')
def health(): return {'status':'ok','rows':len(df),'label':'SYNTHETIC / EDUCATIONAL'}
@app.get('/api/summary')
def summary(): return {'count':len(df),'injuries':int(df.injuries.sum()),'fatalities':int(df.fatalities.sum()),'damage_inr':float(df.property_damage_inr.sum()),'avg_response_min':float(df.response_time_min.mean()),'high_critical_pct':float(df.risk_level.isin(['high','critical']).mean()*100),'label':'SYNTHETIC / EDUCATIONAL'}
@app.get('/api/records')
def records(city:str|None=None,cause:str|None=None,limit:int=200):
 d=df
 if city:d=d[d.city==city]
 if cause:d=d[d.fire_cause==cause]
 return {'count':len(d),'records':clean(d.head(min(limit,1000)).to_dict('records'))}
@app.get('/api/statistics')
def statistics():
 cols=['temperature_c','humidity_pct','wind_speed','response_time_min','building_age_years','population_density','property_damage_inr']; out={}
 for c in cols:
  x=df[c]; q=x.quantile([.25,.5,.75]); out[c]={'count':len(x),'mean':x.mean(),'median':x.median(),'mode':float(x.mode().iloc[0]),'min':x.min(),'max':x.max(),'range':x.max()-x.min(),'variance':x.var(),'std':x.std(),'q1':q[.25],'q3':q[.75],'iqr':q[.75]-q[.25],'p10':x.quantile(.1),'p90':x.quantile(.9),'skew':skew(x),'fisher_kurtosis':kurtosis(x),'iqr_outliers':int(((x<q[.25]-1.5*(q[.75]-q[.25]))|(x>q[.75]+1.5*(q[.75]-q[.25]))).sum())}
 return clean({'columns':out,'missing':df.isna().sum().to_dict(),'duplicates':int(df.duplicated().sum()),'correlation':df[cols].corr().round(3).to_dict(),'kurtosis_convention':'SciPy Fisher excess; normal distribution = 0'})
@app.get('/api/visualizations')
def visualizations():
 def counts(c):return df[c].value_counts().rename_axis('name').reset_index(name='value').to_dict('records')
 return clean({'cities':counts('city'),'causes':counts('fire_cause'),'risk':counts('risk_level'),'seasons':counts('season'),'monthly':df.groupby('month').size().reset_index(name='value').to_dict('records'),'city_month':df.pivot_table(index='city',columns='month',values='incident_id',aggfunc='count',fill_value=0).to_dict(),'scatter':df[['response_time_min','property_damage_inr','building_age_years','fire_station_distance_km','fire_severity']].sample(min(300,len(df)),random_state=2).to_dict('records')})
@app.get('/api/insights')
def insights():
 vals=[]
 def add(title,evidence,meaning):vals.append({'title':title,'evidence':evidence,'interpretation':meaning})
 add('Records',f'{len(df)} rows across {df.city.nunique()} cities','All records are generated for education.')
 for c in ['city','fire_cause','season','fire_severity','building_type','risk_level']:
  z=df[c].value_counts(); add(f'Most frequent {c.replace("_"," ")}',f'{z.index[0]}: {int(z.iloc[0])} ({z.iloc[0]/len(df):.1%})','This category has the highest recorded count in this synthetic sample.')
 add('Response time',f'Mean {df.response_time_min.mean():.1f} min; median {df.response_time_min.median():.1f} min','Mean above median suggests a right tail.')
 add('Estimated damage',f'Median ₹{df.property_damage_inr.median():,.0f}; maximum ₹{df.property_damage_inr.max():,.0f}','Large values pull the distribution upward.')
 add('Injuries and fatalities',f'{int(df.injuries.sum())} injuries; {int(df.fatalities.sum())} fatalities','These are synthetic outcomes.')
 add('Spread',f'{df.fire_spread.mean():.1%} of records mark spread','Synthetic spread labels vary with severity.')
 for c in ['temperature_c','humidity_pct','wind_speed','response_time_min','building_age_years','population_density','property_damage_inr']:
  s=skew(df[c]); k=kurtosis(df[c]); add(f'{c} distribution',f'skew {s:.2f}; Fisher excess kurtosis {k:.2f}',('positive/right-skewed' if s>.5 else 'negative/left-skewed' if s<-.5 else 'near-symmetric')+'; '+('leptokurtic' if k>.5 else 'platykurtic' if k<-.5 else 'near mesokurtic')+'.')
 # One dynamic association
 cor=df[['response_time_min','property_damage_inr']].corr().iloc[0,1]
 add('Response and damage association',f'Pearson r={cor:.2f}','Association does not establish causation; both values are synthetic.')
 add('Seasonality',f'{df.groupby("season").size().idxmax()} has most records ({df.groupby("season").size().max()})','Counts reflect the generated sampling process.')
 return {'items':clean(vals[:20]),'caveat':'Synthetic associations are not causal evidence or official statistics.'}
@app.get('/api/relationships')
def relationships():
 bins=pd.qcut(df.temperature_c,q=6,duplicates='drop')
 weather=df.groupby(bins,observed=True).size().rename_axis('band').reset_index(name='count')
 weather=[{'name':str(row.band),'count':int(row['count'])} for _,row in weather.iterrows()]
 return {'response_damage_r':float(df.response_time_min.corr(df.property_damage_inr)),'age_severity':df.groupby('fire_severity').building_age_years.mean().to_dict(),'distance_response_r':float(df.fire_station_distance_km.corr(df.response_time_min)),'weather_incidents':weather,'cause_severity':pd.crosstab(df.fire_cause,df.fire_severity).to_dict(),'caveat':'Observed synthetic associations and hypotheses only; no causal conclusions.'}
@app.get('/api/download')
def download():
 from fastapi.responses import FileResponse
 return FileResponse(CSV,media_type='text/csv',filename='india_fire_incidents_synthetic.csv')
from fastapi import Query, Response
from scipy.stats import norm, gaussian_kde

def _filtered(city=None,cause=None,building_type=None,search=None):
 d=df
 if city:d=d[d.city==city]
 if cause:d=d[d.fire_cause==cause]
 if building_type:d=d[d.building_type==building_type]
 if search:
  needle=search.lower()
  mask=d.astype(str).apply(lambda col: col.str.lower().str.contains(needle,regex=False)).any(axis=1)
  d=d[mask]
 return d

@app.get('/api/explorer')
def explorer(city:str|None=None,cause:str|None=None,building_type:str|None=None,search:str|None=None,offset:int=Query(0,ge=0),limit:int=Query(25,ge=1,le=200)):
 d=_filtered(city,cause,building_type,search)
 return clean({'total':len(d),'offset':offset,'limit':limit,'records':d.iloc[offset:offset+limit].to_dict('records'),'missing':df.isna().sum().to_dict(),'duplicates':int(df.duplicated().sum()),'facets':{c:sorted(df[c].dropna().unique().tolist()) for c in ['city','fire_cause','building_type']}})

@app.get('/api/download-filtered')
def download_filtered(city:str|None=None,cause:str|None=None,building_type:str|None=None,search:str|None=None):
 d=_filtered(city,cause,building_type,search)
 return Response(d.to_csv(index=False),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=synthetic_fire_records_filtered.csv'})

@app.get('/api/chart-data')
def chart_data():
 numeric=['temperature_c','humidity_pct','wind_speed','response_time_min','building_age_years','population_density','property_damage_inr']
 x=df.response_time_min.to_numpy(); hist,edges=np.histogram(x,bins=18)
 hist_data=[{'x':float((edges[i]+edges[i+1])/2),'count':int(hist[i])} for i in range(len(hist))]
 grid=np.linspace(float(x.min()),float(x.max()),70); kde=gaussian_kde(x)
 kde_data=[{'x':float(a),'density':float(b*len(x)*(edges[1]-edges[0]))} for a,b in zip(grid,kde(grid))]
 hist_data=[{**row,'density':float(np.interp(row['x'],grid,[z['density'] for z in kde_data]))} for row in hist_data]
 qrows=[]
 for city,g in df.groupby('city'):
  vals=g.property_damage_inr
  qrows.append({'city':city,'min':float(vals.min()),'q1':float(vals.quantile(.25)),'median':float(vals.median()),'q3':float(vals.quantile(.75)),'max':float(vals.max())})
 violin={}
 for city,g in df.groupby('city'):
  vals=g.response_time_min.to_numpy(); xx=np.linspace(float(x.min()),float(x.max()),50); den=gaussian_kde(vals)(xx); peak=max(den)
  violin[city]=[{'y':float(a),'width':float(b/peak)} for a,b in zip(xx,den)]
 points=df[['response_time_min','property_damage_inr','building_age_years','fire_station_distance_km','fire_severity','city']].sample(min(300,len(df)),random_state=2)
 mat=df.pivot_table(index='city',columns='month',values='incident_id',aggfunc='count',fill_value=0)
 heat=[{'city':city,'month':int(month),'count':int(mat.loc[city,month])} for city in mat.index for month in mat.columns]
 corr=df[numeric].corr()
 corr_long=[{'x':a,'y':b,'value':float(corr.loc[a,b])} for a in numeric for b in numeric]
 pair=[{'x':a,'y':b,'r':float(corr.loc[a,b])} for i,a in enumerate(numeric) for b in numeric[i+1:]]
 sortedx=np.sort(x); probs=(np.arange(len(x))+.5)/len(x); theoretical=norm.ppf(probs)
 qq=[{'theoretical':float(a),'observed':float(b)} for a,b in zip(theoretical,sortedx)]
 ecdf=[{'x':float(a),'p':float((i*5+1)/len(x))} for i,a in enumerate(sortedx[::5])]
 grp=pd.crosstab(df.fire_cause,df.fire_severity)
 grouped=[{'cause':idx,**{str(col):int(row[col]) for col in grp.columns}} for idx,row in grp.iterrows()]
 seasons=df.groupby('season').size().to_dict()
 treemap=[{'city':c,'cause':cause,'count':int(n)} for (c,cause),n in df.groupby(['city','fire_cause']).size().items()]
 return clean({'histogram':hist_data,'kde':kde_data,'box':qrows,'violin':violin,'scatter':points.to_dict('records'),'monthly':df.assign(period=pd.to_datetime(df.date).dt.to_period('M').astype(str)).groupby('period').size().reset_index(name='count').to_dict('records'),'cities':df.city.value_counts().rename_axis('name').reset_index(name='count').to_dict('records'),'causes':df.fire_cause.value_counts().rename_axis('name').reset_index(name='count').to_dict('records'),'risk':df.risk_level.value_counts().rename_axis('name').reset_index(name='count').to_dict('records'),'seasons':pd.DataFrame([{'name':k,'count':int(v)} for k,v in seasons.items()]).to_dict('records'),'grouped':grouped,'heatmap':heat,'correlation':corr_long,'pairwise':pair,'qq':qq[::5],'ecdf':ecdf,'treemap':treemap,'severity':df.fire_severity.value_counts().rename_axis('name').reset_index(name='count').to_dict('records'),'damage_city':df.groupby('city').property_damage_inr.median().rename_axis('name').reset_index(name='value').to_dict('records'),'building':df.groupby('building_type').size().rename_axis('name').reset_index(name='count').to_dict('records')})





from scipy.stats import binom as binom_dist, norm as normal_dist

@app.get('/api/advanced-analysis')
def advanced_analysis():
 x=df.response_time_min.to_numpy()
 grid=np.linspace(float(x.min()),float(x.max()),80)
 bins=np.arange(0,11)
 p=float(df.injuries.mean()); n=10
 area_df=df.assign(period=pd.to_datetime(df.date).dt.to_period('M').astype(str))
 area=area_df.groupby(['period','fire_severity']).size().unstack(fill_value=0).reset_index()
 city=df.city.value_counts().rename_axis('name').reset_index(name='count')
 numeric=['temperature_c','humidity_pct','wind_speed','response_time_min','building_age_years','population_density','property_damage_inr']
 cross=pd.crosstab(df.fire_cause,df.fire_severity)
 corr=df[numeric].corr(method='spearman').round(3).to_dict()
 return clean({
  'normal': [{'x':float(z),'density':float(normal_dist.pdf(z,x.mean(),x.std(ddof=1))*len(x)*(x.max()-x.min())/18)} for z in grid],
  'binomial':[{'k':int(k),'probability':float(binom_dist.pmf(k,n,p))} for k in bins],
  'area':area.to_dict('records'),
  'polar':df.groupby('month').size().rename_axis('month').reset_index(name='count').to_dict('records'),
  'lollipop':city.to_dict('records'),
  'contingency':[{'cause':idx,**{str(col):int(row[col]) for col in cross.columns}} for idx,row in cross.iterrows()],
  'spearman':corr
 })
