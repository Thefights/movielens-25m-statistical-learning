"""Bounded typed CSV loading benchmark in a fresh process; no dense matrix."""
import argparse,json,pathlib,resource,time
import pandas as pd

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 dtype={'userId':'int32','movieId':'int32','rating':'float32','timestamp':'int64'};rows=[]
 start=time.perf_counter();trial=pd.read_csv(a.raw/'ratings.csv',dtype=dtype,nrows=100_000)
 rows.append({'operation':'typed_loading_trial_100k','rows':len(trial),'seconds':time.perf_counter()-start,'peak_RSS_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'dataframe_deep_bytes':int(trial.memory_usage(deep=True).sum())});del trial
 start=time.perf_counter();count=0;maximum=0
 for frame in pd.read_csv(a.raw/'ratings.csv',dtype=dtype,chunksize=500_000):
  count+=len(frame);maximum=max(maximum,int(frame.memory_usage(deep=True).sum()))
  if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024>7.5*1024**3 or time.perf_counter()-start>1800:raise RuntimeError('Resource ceiling')
 rows.append({'operation':'typed_chunked_loading_full_ratings','rows':count,'seconds':time.perf_counter()-start,'peak_RSS_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'maximum_chunk_dataframe_deep_bytes':maximum,'chunk_rows':500_000})
 assert count==25_000_095
 a.out.write_text(json.dumps({'benchmarks':rows,'dtypes':dtype,'scope':'CSV loading only after strict validation; independent fresh process, warm filesystem cache; not model training time.'},indent=2));print(json.dumps(rows,indent=2))

if __name__=='__main__':main()
