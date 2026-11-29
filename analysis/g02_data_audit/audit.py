"""Full MovieLens G02 audit. All inputs read-only; outputs isolated under --out.
No cleaning, sampling, model fitting or split freeze is performed.
"""
import argparse, csv, datetime as dt, hashlib, json, os, pathlib, platform, resource
import sys, threading, time
import numpy as np
import pandas as pd
import psutil
import scipy
from scipy import sparse

SCHEMAS = {
 'ratings.csv':['userId','movieId','rating','timestamp'],
 'movies.csv':['movieId','title','genres'],
 'links.csv':['movieId','imdbId','tmdbId'],
 'tags.csv':['userId','movieId','tag','timestamp'],
 'genome-scores.csv':['movieId','tagId','relevance'],
 'genome-tags.csv':['tagId','tag'],
}
INT = r'[0-9]+'
NUM = r'(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?'
LOWER_TS = int(dt.datetime(1995,1,9,tzinfo=dt.timezone.utc).timestamp())
UPPER_TS = int(dt.datetime(2019,11,22,tzinfo=dt.timezone.utc).timestamp())

def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  while b:=f.read(8*1024*1024): h.update(b)
 return h.hexdigest()

class Audit:
 def __init__(self, raw, out):
  self.raw=raw; self.out=out; out.mkdir(parents=True,exist_ok=True)
  self.findings=[]; self.bench=[]; self.facts={}; self.schemas={}; self.started=time.perf_counter()
  self.peak_rss=0; self.stop=False; self.stage='initialise'; self.samples=[]
  self.monitor=threading.Thread(target=self.watch,daemon=True); self.monitor.start()
 def watch(self):
  while not self.stop:
   rss=psutil.Process().memory_info().rss; self.peak_rss=max(self.peak_rss,rss)
   if rss>7.5*1024**3 or time.perf_counter()-self.started>1800:
    print('RESOURCE STOP: memory >7.5 GiB or execution >30 minutes',flush=True); os._exit(86)
   time.sleep(.1)
 def add(self,file,rule,count,denom,examples=None,severity='metadata-only',reason='',treatment='Retain raw; document for downstream work.',approval=False,unit='rows'):
  count=int(count); denom=int(denom)
  self.findings.append(dict(id=f'F{len(self.findings)+1:03}',file=file,rule=rule,count=count,
   denominator=denom,unit=unit,fraction=count/denom if denom else None,
   examples=examples or [],severity=severity if count else 'tested-zero',rationale=reason,
   proposed_treatment=treatment,downstream_owner='Mae (G03/G05)',approval_required=approval,
   approval_state='proposed' if count and approval else 'no transformation performed'))
 def flag(self,file,df,rule,mask,**kw):
  mask=np.asarray(mask,dtype=bool); examples=[]
  for j in np.flatnonzero(mask)[:3]:
   idx=int(df.index[j]); examples.append({'data_row':idx+1,'record':df.iloc[j].to_dict()})
  self.add(file,rule,mask.sum(),len(df),examples,**kw)
 def timed(self, label, action, **fields):
  t=time.perf_counter(); rss=psutil.Process().memory_info().rss; result=action()
  self.bench.append({'operation':label,'seconds':time.perf_counter()-t,'rss_after_bytes':psutil.Process().memory_info().rss,
   'rss_before_bytes':rss,'process_peak_rss_bytes_to_date':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,**fields})
  print(label,round(self.bench[-1]['seconds'],3),'seconds',flush=True); return result
 def structure(self,file):
  n=0; bad=[]; controls=0
  with (self.raw/file).open(encoding='utf-8',errors='strict',newline='') as f:
   reader=csv.reader(f,strict=True); header=next(reader)
   for row in reader:
    n+=1
    if len(row)!=len(SCHEMAS[file]) and len(bad)<5:bad.append({'data_row':n,'end_physical_line':reader.line_num,'fields':len(row)})
    if len(row)!=len(SCHEMAS[file]):controls+=1
  self.schemas[file]={'expected_header':SCHEMAS[file],'actual_header':header,'rows':n,
   'encoding':'UTF-8 strict, entire file decoded','csv_parser':'Python csv.reader strict=True, entire file',
   'coercion':'none; strings preserved; numeric validation precedes casting'}
  self.add(file,'header_mismatch',int(header!=SCHEMAS[file]),1,[header] if header!=SCHEMAS[file] else [],severity='blocking',treatment='Stop dependent analysis; investigate source.')
  self.add(file,'wrong_field_count',controls,n,bad,severity='blocking',treatment='Stop dependent analysis; investigate source.')
  self.add(file,'UTF8_decode_or_CSV_parse_failure',0,n,severity='blocking',reason='Full strict parser completed; an exception would abort the run.')
  assert header==SCHEMAS[file] and controls==0, file
 def read(self,file):return pd.read_csv(self.raw/file,dtype=str,keep_default_na=False,encoding='utf-8',on_bad_lines='error')
 def missing(self,file,df):
  for col in df:self.flag(file,df,f'{col}:empty',df[col].str.strip().eq(''),severity='core' if col in ['movieId','userId','timestamp','rating','tagId','relevance'] else 'metadata-only',reason='Blank or whitespace field; literal NA strings are not silently treated as null.')
 def ints(self,file,df,cols):
  result={}
  for col in cols:
   valid=df[col].str.fullmatch(INT)
   self.flag(file,df,f'{col}:invalid_integer_lexeme',~valid,severity='blocking')
   if not valid.all():raise ValueError(f'{file}:{col} invalid integer; no silent coercion')
   result[col]=df[col].to_numpy(dtype=np.int64)
   self.flag(file,df,f'{col}:nonpositive',result[col]<=0,severity='core')
  return result
 def numeric(self,file,df,col,lo,hi,half=False):
  valid=df[col].str.fullmatch(NUM)
  self.flag(file,df,f'{col}:invalid_numeric_lexeme',~valid,severity='blocking')
  if not valid.all():raise ValueError(f'{file}:{col} invalid numeric; no silent coercion')
  a=df[col].to_numpy(dtype=np.float64)
  self.flag(file,df,f'{col}:out_of_range_or_nonfinite',~np.isfinite(a)|(a<lo)|(a>hi),severity='core')
  if half:self.flag(file,df,f'{col}:not_half_star',np.abs(a*2-np.round(a*2))>1e-9,severity='core')
  return a
 def small(self):
  movies=self.timed('load_movies',lambda:self.read('movies.csv'));self.missing('movies.csv',movies)
  mi=self.ints('movies.csv',movies,['movieId'])['movieId']; self.movie_ids=np.unique(mi)
  self.flag('movies.csv',movies,'duplicate_movie_key_excess_rows',movies.movieId.duplicated(),severity='core',treatment='Investigate before joins; do not drop arbitrarily.',approval=True)
  self.flag('movies.csv',movies,'duplicate_full_row_excess',movies.duplicated(),severity='metadata-only')
  self.flag('movies.csv',movies,'duplicate_title_excess',movies.title.duplicated(),reason='Same title does not imply same movie; IDs remain the keys.')
  self.flag('movies.csv',movies,'title_without_terminal_year',~movies.title.str.contains(r'\(\d{4}(?:–\d{4})?\)$',regex=True),reason='Descriptive title convention only; not an interaction exclusion.')
  self.flag('movies.csv',movies,'no_genres_listed',movies.genres.eq('(no genres listed)'),reason='Metadata coverage limitation; do not exclude from core models.')
  genres=set('Action Adventure Animation Children Comedy Crime Documentary Drama Fantasy Film-Noir Horror Musical Mystery Romance Sci-Fi Thriller War Western'.split())|{"Children's",'(no genres listed)'}
  self.flag('movies.csv',movies,'unknown_genre_token',movies.genres.apply(lambda s:any(x not in genres for x in s.split('|'))))
  self.flag('movies.csv',movies,'nonASCII_title',movies.title.str.contains(r'[^\x00-\x7f]'),severity='informational',reason='UTF-8 content is valid; preserve Unicode.')
  self.flag('movies.csv',movies,'text_control_character',movies.title.str.contains(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]'))
  links=self.timed('load_links',lambda:self.read('links.csv'));self.missing('links.csv',links)
  li=self.ints('links.csv',links,['movieId'])['movieId']
  self.flag('links.csv',links,'duplicate_movie_key_excess_rows',links.movieId.duplicated(),severity='core',approval=True)
  for col in ['imdbId','tmdbId']:
   present=links[col].ne('')
   self.flag('links.csv',links,f'{col}:invalid_nonempty_ID',present&~links[col].str.fullmatch(INT))
   self.flag('links.csv',links,f'{col}:duplicate_nonempty_external_ID_excess',present&links[col].where(present).duplicated(),reason='Potential many-to-one enrichment joins; preserve leading zeros; never merge core movie IDs on external ID.')
  self.keydiff('movies_minus_links',self.movie_ids,li);self.keydiff('links_minus_movies',li,self.movie_ids)
  gt=self.read('genome-tags.csv');self.missing('genome-tags.csv',gt)
  self.genome_tag_ids=self.ints('genome-tags.csv',gt,['tagId'])['tagId']
  self.flag('genome-tags.csv',gt,'duplicate_tag_key_excess_rows',gt.tagId.duplicated(),severity='metadata-only')
  self.flag('genome-tags.csv',gt,'duplicate_tag_text_excess_rows',gt.tag.duplicated())
  self.flag('genome-tags.csv',gt,'text_control_character',gt.tag.str.contains(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]'))
  self.facts['metadata']={'movies':len(movies),'links':len(links),'genome_tags':len(gt),'genre_tokens':sorted(set('|'.join(movies.genres).split('|')))}
 def keydiff(self,name,a,b):
  au=np.unique(a);d=np.setdiff1d(au,np.unique(b));self.add('cross-source',name,len(d),len(au),d[:10].astype(int).tolist(),unit='distinct IDs',reason='Coverage difference; its core versus metadata implication is documented in schema_and_keys.md.')
  return d
 def ratings(self):
  fn='ratings.csv'; arrays={k:[] for k in SCHEMAS[fn]}; offset=0
  for df in pd.read_csv(self.raw/fn,dtype=str,keep_default_na=False,chunksize=500_000,on_bad_lines='error',encoding='utf-8'):
   self.missing(fn,df);ints=self.ints(fn,df,['userId','movieId','timestamp']);r=self.numeric(fn,df,'rating',.5,5,True)
   self.flag(fn,df,'timestamp_outside_published_calendar_window',(ints['timestamp']<LOWER_TS)|(ints['timestamp']>=UPPER_TS),severity='core')
   self.flag(fn,df,'orphan_movie_interaction',~np.isin(ints['movieId'],self.movie_ids),severity='core',approval=True)
   for k in ints:arrays[k].append(ints[k].astype(np.int32 if k!='timestamp' else np.int64))
   arrays['rating'].append(r.astype(np.float32));offset+=len(df)
  self.u=np.concatenate(arrays.pop('userId'));self.m=np.concatenate(arrays.pop('movieId'))
  self.r=np.concatenate(arrays.pop('rating'));self.ts=np.concatenate(arrays.pop('timestamp'));del arrays
  n=len(self.u);users,uc=np.unique(self.u,return_counts=True);items,ic=np.unique(self.m,return_counts=True)
  self.users=users;self.items=items;self.uc=uc;self.ic=ic
  keys=self.u.astype(np.uint64)*np.uint64(2**32)+self.m.astype(np.uint64)
  unique,cnt=np.unique(keys,return_counts=True);repeated=unique[cnt>1]
  examples=[{'userId':int(k//np.uint64(2**32)),'movieId':int(k%np.uint64(2**32)),'rows':int(c)} for k,c in zip(repeated[:5],cnt[cnt>1][:5])]
  self.add(fn,'repeated_user_movie_pair_excess_rows',np.maximum(cnt-1,0).sum(),n,examples,severity='core',reason='Repeated ratings require investigation; not automatically an error.',approval=True)
  self.add(fn,'repeated_user_movie_pair_groups',len(repeated),len(unique),examples,severity='core',unit='distinct pairs',approval=True)
  del keys,unique,cnt
  self.add(fn,'users_below_published_minimum_20_ratings',(uc<20).sum(),len(users),users[uc<20][:5].tolist(),severity='core',unit='users')
  self.add(fn,'source_order_user_movie_regressions',((self.u[1:]<self.u[:-1])|((self.u[1:]==self.u[:-1])&(self.m[1:]<self.m[:-1]))).sum(),n-1,severity='informational')
  self.add(fn,'timestamp_regressions_within_source_user_order',((self.u[1:]==self.u[:-1])&(self.ts[1:]<self.ts[:-1])).sum(),n-1,severity='informational',reason='File is sorted by user/movie rather than time; temporal split MUST sort explicitly.')
  vals,counts=np.unique(self.r,return_counts=True)
  self.facts['ratings']={'rows':n,'users':len(users),'rated_movies':len(items),'min_user_history':int(uc.min()),'max_user_history':int(uc.max()),
   'min_timestamp':int(self.ts.min()),'max_timestamp':int(self.ts.max()),'min_UTC':dt.datetime.fromtimestamp(int(self.ts.min()),dt.timezone.utc).isoformat(),
   'max_UTC':dt.datetime.fromtimestamp(int(self.ts.max()),dt.timezone.utc).isoformat(),
   'rating_counts':dict(zip(map(str,vals.tolist()),map(int,counts))), 'relevant_rows_rating_ge4':int((self.r>=4).sum()),
   'density_rated_catalogue':n/(len(users)*len(items)),'sparsity_rated_catalogue':1-n/(len(users)*len(items)),
   'density_metadata_catalogue':n/(len(users)*len(self.movie_ids)),'user_history_quantiles':dict(zip(['min','p25','p50','p75','p90','p95','p99','max'],np.quantile(uc,[0,.25,.5,.75,.9,.95,.99,1]).tolist()))}
  ordered=np.sort(ic)[::-1];head=int(np.searchsorted(np.cumsum(ordered),.8*n)+1)
  self.facts['exploratory_full_data_concentration']={'scope':'Descriptive audit only; NEVER use as training popularity or frozen head/tail.',
   'movies_to_cover_80pct':head,'fraction_of_rated_movies':head/len(items),'top_1pct_movie_interaction_share':float(ordered[:int(np.ceil(.01*len(items)))].sum()/n),
   'movies_with_1_rating':int((ic==1).sum()),'movies_with_le5_ratings':int((ic<=5).sum())}
  self.keydiff('metadata_movies_without_ratings',self.movie_ids,items);self.keydiff('ratings_movies_without_metadata',items,self.movie_ids)
  pd.DataFrame({'userId':users,'rating_count':uc}).to_csv(self.out/'user_history_counts.csv',index=False)
  pd.DataFrame({'movieId':items,'rating_count':ic}).to_csv(self.out/'movie_activity_counts.csv',index=False)
 def tags(self):
  fn='tags.csv';df=self.timed('load_tags',lambda:self.read(fn));self.missing(fn,df)
  a=self.ints(fn,df,['userId','movieId','timestamp'])
  self.flag(fn,df,'timestamp_outside_published_calendar_window',(a['timestamp']<LOWER_TS)|(a['timestamp']>=UPPER_TS))
  self.flag(fn,df,'duplicate_full_row_excess',df.duplicated())
  self.flag(fn,df,'repeated_user_movie_tag_excess',df.duplicated(['userId','movieId','tag']),reason='Same tag may be applied repeatedly; no automatic deletion.')
  self.flag(fn,df,'tag_surrounding_whitespace',df.tag.ne(df.tag.str.strip()))
  self.flag(fn,df,'tag_control_character',df.tag.str.contains(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]'))
  self.flag(fn,df,'nonASCII_tag',df.tag.str.contains(r'[^\x00-\x7f]'),severity='informational',reason='Valid UTF-8, preserve.')
  self.flag(fn,df,'orphan_movie_tag_row',~np.isin(a['movieId'],self.movie_ids))
  self.flag(fn,df,'tag_user_without_ratings_row',~np.isin(a['userId'],self.users),reason='Tag-only users are optional metadata users, not missing core rating users.')
  self.keydiff('tag_users_without_ratings',a['userId'],self.users);self.keydiff('rating_users_without_tags',self.users,a['userId'])
  self.keydiff('tag_movies_without_metadata',a['movieId'],self.movie_ids);self.keydiff('metadata_movies_without_tags',self.movie_ids,a['movieId'])
  self.facts['tags']={'rows':len(df),'users':len(np.unique(a['userId'])),'movies':len(np.unique(a['movieId'])),'unique_tag_text':int(df.tag.nunique()),
   'min_UTC':dt.datetime.fromtimestamp(int(a['timestamp'].min()),dt.timezone.utc).isoformat(),'max_UTC':dt.datetime.fromtimestamp(int(a['timestamp'].max()),dt.timezone.utc).isoformat()}
 def genome(self):
  fn='genome-scores.csv';keys=[];mi=[];ti=[]
  for df in pd.read_csv(self.raw/fn,dtype=str,keep_default_na=False,chunksize=500_000,on_bad_lines='error',encoding='utf-8'):
   self.missing(fn,df);a=self.ints(fn,df,['movieId','tagId']);self.numeric(fn,df,'relevance',0,1)
   self.flag(fn,df,'orphan_movie_score',~np.isin(a['movieId'],self.movie_ids))
   self.flag(fn,df,'orphan_genome_tag_score',~np.isin(a['tagId'],self.genome_tag_ids))
   keys.append(a['movieId'].astype(np.uint64)*np.uint64(2**32)+a['tagId'].astype(np.uint64));mi.append(a['movieId'].astype(np.int32));ti.append(a['tagId'].astype(np.int32))
  keys=np.concatenate(keys);ids,counts=np.unique(keys,return_counts=True);m=np.concatenate(mi);tag=np.concatenate(ti)
  self.add(fn,'duplicate_movie_tag_key_excess_rows',np.maximum(counts-1,0).sum(),len(keys),[int(x) for x in ids[counts>1][:5]],severity='metadata-only')
  gm,gc=np.unique(m,return_counts=True);gt,tc=np.unique(tag,return_counts=True)
  self.add(fn,'movies_without_exactly_all_genome_tags',(gc!=len(self.genome_tag_ids)).sum(),len(gm),gm[gc!=len(self.genome_tag_ids)][:5].tolist(),unit='movies')
  self.add(fn,'tag_ids_without_every_genome_movie',(tc!=len(gm)).sum(),len(gt),gt[tc!=len(gm)][:5].tolist(),unit='genome tags')
  self.keydiff('metadata_movies_without_genome',self.movie_ids,gm);self.keydiff('rated_movies_without_genome',self.items,gm)
  self.keydiff('genome_movies_without_metadata',gm,self.movie_ids);self.keydiff('genome_tag_descriptions_without_scores',self.genome_tag_ids,gt)
  self.facts['genome']={'rows':len(keys),'movies':len(gm),'tags':len(gt),'expected_cartesian_rows':len(gm)*len(self.genome_tag_ids),
   'metadata_movie_coverage':len(np.intersect1d(gm,self.movie_ids))/len(self.movie_ids),'rated_movie_coverage':len(np.intersect1d(gm,self.items))/len(self.items)}
 def feasibility(self):
  # Small trial precedes the full sparse construction. Compact positions, never raw maximum IDs.
  def trial():
   k=min(100_000,len(self.u));_,u=np.unique(self.u[:k],return_inverse=True);_,m=np.unique(self.m[:k],return_inverse=True)
   x=sparse.coo_matrix((self.r[:k],(u,m))).tocsr();return {'rows':k,'shape':list(x.shape),'nnz':int(x.nnz),'bytes':int(x.data.nbytes+x.indices.nbytes+x.indptr.nbytes)}
  self.facts['sparse_trial']=self.timed('bounded_sparse_trial_100k',trial,scope='first 100k source rows; engineering trial, not sample inference')
  def full():
   u=np.searchsorted(self.users,self.u).astype(np.int32);m=np.searchsorted(self.items,self.m).astype(np.int32)
   x=sparse.coo_matrix((self.r,(u,m)),shape=(len(self.users),len(self.items)),dtype=np.float32).tocsr()
   self.matrix=x
   return {'shape':list(x.shape),'nnz':int(x.nnz),'data_dtype':str(x.data.dtype),'indices_dtype':str(x.indices.dtype),
    'indptr_dtype':str(x.indptr.dtype),'storage_bytes':int(x.data.nbytes+x.indices.nbytes+x.indptr.nbytes),
    'dense_float32_counterfactual_bytes':int(x.shape[0]*x.shape[1]*4)}
  self.facts['sparse_full']=self.timed('full_sparse_COO_to_CSR',full,scope='all rating rows, no dense matrix')
  assert self.matrix.nnz==len(self.u),'Repeated pairs would aggregate in CSR; investigate before modelling'
  # Candidate enumeration benchmark only: no model training, no saved recommendations.
  def candidates():
   counts=[];catalogue=np.arange(len(self.items),dtype=np.int32)
   selected=np.unique(np.linspace(0,len(self.users)-1,min(100,len(self.users)),dtype=int))
   for i in selected:
    known=self.matrix.indices[self.matrix.indptr[i]:self.matrix.indptr[i+1]]
    eligible=np.setdiff1d(catalogue,known,assume_unique=True);counts.append(len(eligible))
   return {'users_measured':len(selected),'users_selection':'100 evenly spaced compact user IDs',
     'min_candidates':min(counts),'max_candidates':max(counts),'mean_candidates':float(np.mean(counts)),
     'scope':'All-history exclusion, full descriptive catalogue, enumeration only; not a training split or model-ranking speed claim.'}
  self.facts['candidate_enumeration']=self.timed('candidate_enumeration_100_users',candidates,scope='engineering microbenchmark only')
  # Timestamp sort is exploratory; no split files persisted or test model metrics inspected.
  order=self.timed('sort_user_timestamp_movie',lambda:np.lexsort((self.m,self.ts,self.u)))
  su=self.u[order];st=self.ts[order];sr=self.r[order];sm=self.m[order]
  starts=np.r_[0,np.flatnonzero(su[1:]!=su[:-1])+1];lens=np.diff(np.r_[starts,len(su)])
  ties=(su[1:]==su[:-1])&(st[1:]==st[:-1]);self.facts['temporal_ties']={'adjacent_equal_user_timestamp':int(ties.sum()),'users_with_timestamp_ties':int(len(np.unique(su[1:][ties]))),'tie_break_used_for_scenarios':'movieId ascending, exploratory only; policy defined in G05 and independently verified in G07'}
  scenarios=[]
  for mintrain in [5,10,20]:
   train_n=np.floor(.8*lens).astype(int);val_n=np.floor(.1*lens).astype(int);test_n=lens-train_n-val_n
   vb=starts+train_n;tb=vb+val_n;ends=starts+lens
   rel=(sr>=4).astype(np.int32);cum=np.r_[0,np.cumsum(rel,dtype=np.int64)]
   valrel=cum[tb]-cum[vb];testrel=cum[ends]-cum[tb]
   eligible=(train_n>=mintrain)&(val_n>=1)&(test_n>=1)
   scenarios.append({'name':'80/10/remainder','minimum_training_history':mintrain,'users_with_history_and_nonempty_holdouts':int(eligible.sum()),
    'users_also_relevant_validation':int((eligible&(valrel>0)).sum()),'users_also_relevant_validation_and_test':int((eligible&(valrel>0)&(testrel>0)).sum()),
    'users_train_val_boundary_timestamp_tie':int((eligible&(st[vb-1]==st[vb])).sum()),
    'users_val_test_boundary_timestamp_tie':int((eligible&(st[tb-1]==st[tb])).sum())})
  # One exploratory scenario quantifies item cold start, not chosen/frozen.
  train_end=starts+np.floor(.8*lens).astype(int);val_end=train_end+np.floor(.1*lens).astype(int)
  pos=np.arange(len(su),dtype=np.int32)-np.repeat(starts,lens)
  train=pos<np.repeat(np.floor(.8*lens).astype(int),lens)
  vbound=np.repeat(np.floor(.8*lens).astype(int)+np.floor(.1*lens).astype(int),lens)
  val=(~train)&(pos<vbound);test=(~train)&(~val)
  train_items=np.unique(sm[train]);vcold=~np.isin(sm[val],train_items);tcold=~np.isin(sm[test],train_items)
  self.facts['exploratory_temporal_scenarios']={'warning':'NOT selected or frozen. Full-data descriptive feasibility; no model evaluation. Relevant=rating>=4.0 provisionally. Counts do not yet apply train-catalogue evaluability filters.',
   'scenarios':scenarios,'cold_start_80_10_remainder_all_users':{'train_rows':int(train.sum()),'validation_rows':int(val.sum()),'test_rows':int(test.sum()),
    'training_observed_movies':len(train_items),'validation_unseen_training_movies':len(np.setdiff1d(np.unique(sm[val]),train_items)),
    'test_unseen_training_movies':len(np.setdiff1d(np.unique(sm[test]),train_items)),
    'validation_item_cold_start_rows':int(vcold.sum()),'test_item_cold_start_rows':int(tcold.sum()),
    'validation_relevant_item_cold_start_rows':int((vcold&(sr[val]>=4)).sum()),'test_relevant_item_cold_start_rows':int((tcold&(sr[test]>=4)).sum()),
    'training_max_UTC':dt.datetime.fromtimestamp(int(st[train].max()),dt.timezone.utc).isoformat(),
    'validation_min_UTC':dt.datetime.fromtimestamp(int(st[val].min()),dt.timezone.utc).isoformat(),
    'global_time_overlap':bool(st[train].max()>st[val].min())}}
 def aggregate(self):
  # Chunk rules are summed so denominators refer to entire source, not a single chunk.
  grouped={}
  for f in self.findings:
   key=(f['file'],f['rule'])
   if key not in grouped:grouped[key]=dict(f)
   else:
    g=grouped[key];g['count']+=f['count'];g['denominator']+=f['denominator'];g['examples']=(g['examples']+f['examples'])[:5]
    if f['count']:g['severity']=f['severity'];g['approval_state']=f['approval_state']
  self.findings=list(grouped.values())
  for i,f in enumerate(self.findings):
   f['id']=f'F{i+1:03}';f['fraction']=f['count']/f['denominator'] if f['denominator'] else None
 def verify_samples(self):
  # Independent csv reader checks up to 3 flagged source records for each row-level finding.
  targets={}
  for f in self.findings:
   for e in f['examples'][:3]:
    if isinstance(e,dict) and 'data_row' in e and 'record' in e:
     targets.setdefault(f['file'],{})[e['data_row']]=e['record']
  checked=[]
  for fn,requested in targets.items():
   with (self.raw/fn).open(encoding='utf-8',newline='') as handle:
    rd=csv.DictReader(handle)
    for idx,row in enumerate(rd,1):
     if idx in requested:
      assert row==requested[idx],(fn,idx);checked.append({'file':fn,'data_row':idx,'record':row,'result':'PASS: raw csv.DictReader equals flagged pandas record'})
     if idx>=max(requested):break
  self.samples=checked
 def save(self):
  self.aggregate();self.verify_samples();self.stop=True;self.monitor.join()
  env={'python':sys.version,'pandas':pd.__version__,'numpy':np.__version__,'scipy':scipy.__version__,'psutil':psutil.__version__,
   'platform':platform.platform(),'machine':platform.machine(),'cpu_count':os.cpu_count(),'total_RAM_bytes':psutil.virtual_memory().total,
   'available_RAM_at_finish':psutil.virtual_memory().available,'process_peak_RSS_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
   'wall_seconds':time.perf_counter()-self.started,'date_UTC':dt.datetime.now(dt.timezone.utc).isoformat(),'seed':'not used; deterministic full-data audit',
   'stop_criteria':'7.5 GiB process RSS or 30 minutes audit total; no paid compute','raw_path':str(self.raw.resolve()),'command':'python analysis/audit.py --raw PATH_TO_ML25M --out evidence/run'}
  for name,obj in [('facts',self.facts),('schema',self.schemas),('findings',self.findings),('sample_verification',self.samples),('environment',env)]:
   (self.out/f'{name}.json').write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
  flat=[{**f,'examples':json.dumps(f['examples'],ensure_ascii=False)} for f in self.findings]
  pd.DataFrame(flat).to_csv(self.out/'audit_findings.csv',index=False)
  pd.DataFrame(self.bench).to_csv(self.out/'benchmark_results.csv',index=False)
  print(json.dumps({'finished':True,'rules':len(self.findings),'positive_findings':sum(f['count']>0 for f in self.findings),'peak_GiB':env['process_peak_RSS_bytes']/1024**3,'wall_seconds':env['wall_seconds']}),flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 audit=Audit(a.raw,a.out)
 before={fn:sha256(a.raw/fn) for fn in SCHEMAS}
 for fn in SCHEMAS:audit.timed('strict_csv_scan_'+fn,lambda fn=fn:audit.structure(fn),scope='all rows')
 audit.small();audit.timed('full_ratings_validation_and_counts',audit.ratings,scope='all ratings');audit.tags();audit.timed('full_genome_validation',audit.genome,scope='all genome scores')
 audit.feasibility()
 after={fn:sha256(a.raw/fn) for fn in SCHEMAS};assert before==after,'Raw input changed during audit'
 audit.facts['raw_hashes_unchanged']=before==after;audit.facts['input_sha256']=after
 audit.save()

if __name__=='__main__':main()
