"""Reproduce the SQL and prediction tables from the frozen course extracts."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
df = pd.read_csv(DATA / 'dataset_part_2.csv')
df['Class'] = df.Outcome.str.startswith('True').astype(int)
dash_data = pd.read_csv(DATA / 'spacex_launch_dash.csv')
geo = pd.read_csv(DATA / 'spacex_launch_geo.csv')
sql = pd.read_csv(DATA / 'Spacex.csv').rename(columns={'Landing _Outcome':'Landing_Outcome'})
sql.Date = pd.to_datetime(sql.Date, format='%d-%m-%Y').dt.strftime('%Y-%m-%d')
for c in sql.select_dtypes('object'):
    sql[c] = sql[c].str.strip()
db = sqlite3.connect(':memory:')
sql.to_sql('launches',db,index=False)
queries = [
"SELECT DISTINCT Launch_Site AS Site FROM launches ORDER BY Site",
"SELECT Date, Launch_Site AS Site, Payload FROM launches WHERE Launch_Site LIKE 'CCA%' ORDER BY Date LIMIT 5",
"SELECT SUM(PAYLOAD_MASS__KG_) AS NASA_CRS_kg FROM launches WHERE Customer='NASA (CRS)'",
"SELECT ROUND(AVG(PAYLOAD_MASS__KG_),2) AS Mean_kg, COUNT(*) AS Flights FROM launches WHERE Booster_Version LIKE 'F9 v1.1%'",
"SELECT MIN(Date) AS First_ground_pad_success FROM launches WHERE Landing_Outcome='Success (ground pad)'",
"SELECT DISTINCT Booster_Version AS Booster, PAYLOAD_MASS__KG_ AS kg FROM launches WHERE Landing_Outcome='Success (drone ship)' AND PAYLOAD_MASS__KG_ > 4000 AND PAYLOAD_MASS__KG_ < 6000 ORDER BY kg",
"SELECT Mission_Outcome AS Mission_outcome, COUNT(*) AS Flights FROM launches GROUP BY Mission_Outcome ORDER BY Flights DESC",
"SELECT DISTINCT Booster_Version AS Booster, PAYLOAD_MASS__KG_ AS kg FROM launches WHERE PAYLOAD_MASS__KG_=(SELECT MAX(PAYLOAD_MASS__KG_) FROM launches) ORDER BY Booster",
"SELECT strftime('%m',Date) AS Month, Booster_Version AS Booster, Launch_Site AS Site FROM launches WHERE Date LIKE '2015-%' AND Landing_Outcome='Failure (drone ship)' ORDER BY Date",
"SELECT Landing_Outcome AS Outcome, COUNT(*) AS Flights FROM launches WHERE Date BETWEEN '2010-06-04' AND '2017-03-20' GROUP BY Outcome ORDER BY Flights DESC, Outcome"]
tables = [pd.read_sql_query(q,db) for q in queries]

# Four transparent classifiers share the same training-only scaling.
# These preflight variables exclude outcome, landing-pad ID and lifetime reuse count.
x = pd.concat([df[['FlightNumber','PayloadMass','Flights','GridFins','Reused','Legs','Block']].astype(float),
               pd.get_dummies(df[['Orbit','LaunchSite']],dtype=float)],axis=1).to_numpy()
y = df.Class.to_numpy()
def predict(train, test, model, par):
    mu, sd = x[train].mean(0), x[train].std(0)
    sd[sd==0] = 1
    a, b = (x[train]-mu)/sd, (x[test]-mu)/sd
    target = y[train]
    if model=='Logistic regression':
        a = np.column_stack([np.ones(len(a)),a])
        b = np.column_stack([np.ones(len(b)),b])
        w = np.zeros(a.shape[1])
        for _ in range(1200):
            p = 1/(1+np.exp(-np.clip(a@w,-30,30)))
            w -= 0.1*(a.T@(p-target)/len(a)+par*np.r_[0,w[1:]])
        return (b@w >= 0).astype(int)
    if model=='Nearest neighbors':
        dist = ((b[:,None,:]-a[None,:,:])**2).sum(2)
        return (target[np.argsort(dist,axis=1,kind='stable')[:,:par]].mean(1)>=0.5).astype(int)
    if model=='Linear SVM':
        # Batch subgradient descent on L2-regularized hinge loss.
        labels=2*target-1
        w=np.zeros(a.shape[1])
        bias=0.0
        for step in range(900):
            active=labels*(a@w+bias)<1
            lr=0.15/np.sqrt(1+step/30)
            w-=lr*(w-par*(a[active].T@labels[active])/len(a))
            bias+=lr*par*labels[active].sum()/len(a)
        return (b@w+bias>=0).astype(int)
    # CART chooses each split by the reduction in weighted Gini impurity.
    def tree(rows,depth):
        ys=target[rows]
        if depth==par or np.all(ys==ys[0]):return int(ys.mean()>=0.5)
        best=None
        loss=len(rows)*ys.mean()*(1-ys.mean())
        for col in range(a.shape[1]):
            vals=np.unique(a[rows,col])
            for threshold in (vals[:-1]+vals[1:])/2:
                left=rows[a[rows,col]<=threshold];right=rows[a[rows,col]>threshold]
                if min(len(left),len(right))<2:continue
                error=sum(len(v)*target[v].mean()*(1-target[v].mean()) for v in (left,right))
                if error<loss-1e-10:loss=error;best=(col,threshold,left,right)
        if best is None:return int(ys.mean()>=0.5)
        col,thr,left,right=best
        return col,thr,tree(left,depth+1),tree(right,depth+1)
    root=tree(np.arange(len(a)),0)
    def classify(row):
        node=root
        while isinstance(node,tuple):
            col,thr,left,right=node
            node=left if row[col]<=thr else right
        return node
    return np.array([classify(row) for row in b])

grid={'Logistic regression':[0.01,0.1,1.0], 'Nearest neighbors':[3,5,9],
      'Linear SVM':[0.1,1,10], 'Decision tree':[2,3,5]}
rng=np.random.default_rng(42)
groups=[rng.permutation(np.where(y==k)[0]) for k in (0,1)]
test=np.concatenate([g[:len(g)//5] for g in groups])
folds=[np.concatenate(v) for v in zip(*[np.array_split(g[len(g)//5:],4) for g in groups])]
train=np.concatenate(folds)
results=[]
for model,params in grid.items():
    scores=[]
    for par in params:
        scores.append(np.mean([np.mean(predict(np.setdiff1d(train,f),f,model,par)==y[f]) for f in folds]))
    best=int(np.argmax(scores))
    preds=predict(train,test,model,params[best])
    results.append((model,params[best],scores[best],np.mean(preds==y[test]),preds))
winner=max(results,key=lambda r:r[2])
matrix=pd.crosstab(pd.Series(y[test],name='Observed'),pd.Series(winner[4],name='Predicted')).reindex(index=[0,1],columns=[0,1],fill_value=0)
if __name__=='__main__':
    for q,t in zip(queries,tables): print(q,t.to_string(index=False),sep='\n')
    print(pd.DataFrame([r[:4] for r in results],columns=['Model','Setting','CV','Test']).to_string(index=False))
    print(matrix)
