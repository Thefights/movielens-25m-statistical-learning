"""Independent standard-library full-rating cross-check + selected-user scenarios.
Does not import audit.py, pandas, NumPy or SciPy. Detects disagreement by assertion.
"""
import argparse, collections, csv, datetime, hashlib, json, pathlib, time

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=pathlib.Path,required=True);p.add_argument('--evidence',type=pathlib.Path,required=True);a=p.parse_args()
 expected=json.loads((a.evidence/'facts.json').read_text());schema=json.loads((a.evidence/'schema.json').read_text());start=time.perf_counter()
 users=collections.Counter();movies=collections.Counter();ratings=collections.Counter();n=0;lo=None;hi=None;prev=None;repeat=0;regress=0;relevant=0
 selected={1,2,3,100,1000,10000,50000,100000,162541};selected_records={u:[] for u in selected}
 scenario_counts={k:collections.Counter() for k in [5,10,20]};train_items=set()
 val_items=collections.Counter();test_items=collections.Counter();valrel_items=collections.Counter();testrel_items=collections.Counter()
 totals=collections.Counter();group=[];current_user=None;train_max=0;val_min=2**63
 def finish_user(u, rows):
  nonlocal train_max,val_min
  if not rows:return
  rows.sort();nn=len(rows);nt=nn*8//10;nv=nn//10;vb=nt;tb=nt+nv
  va=rows[vb:tb];te=rows[tb:];vr=sum(x[2]>=4 for x in va);tr=sum(x[2]>=4 for x in te)
  for minimum,c in scenario_counts.items():
   eligible=nt>=minimum and nv>=1 and len(te)>=1
   c['users_with_history_and_nonempty_holdouts']+=eligible
   c['users_also_relevant_validation']+=eligible and vr>0
   c['users_also_relevant_validation_and_test']+=eligible and vr>0 and tr>0
   c['users_train_val_boundary_timestamp_tie']+=eligible and rows[vb-1][0]==rows[vb][0]
   c['users_val_test_boundary_timestamp_tie']+=eligible and rows[tb-1][0]==rows[tb][0]
  train_items.update(x[1] for x in rows[:nt]);train_max=max(train_max,rows[nt-1][0]);val_min=min(val_min,va[0][0])
  val_items.update(x[1] for x in va);test_items.update(x[1] for x in te)
  valrel_items.update(x[1] for x in va if x[2]>=4);testrel_items.update(x[1] for x in te if x[2]>=4)
  totals['train_rows']+=nt;totals['validation_rows']+=nv;totals['test_rows']+=len(te)
  ties=sum(rows[i-1][0]==rows[i][0] for i in range(1,nn));totals['adjacent_equal_user_timestamp']+=ties;totals['users_with_timestamp_ties']+=ties>0
 with (a.raw/'ratings.csv').open(encoding='utf-8',newline='') as f:
  rd=csv.reader(f);assert next(rd)==['userId','movieId','rating','timestamp']
  for row in rd:
   u,m=int(row[0]),int(row[1]);r=float(row[2]);t=int(row[3]);n+=1
   users[u]+=1;movies[m]+=1;ratings[str(r)]+=1;relevant+=r>=4
   lo=t if lo is None else min(lo,t);hi=t if hi is None else max(hi,t)
   if prev is not None:repeat+=(u,m)==prev;regress+=(u,m)<prev
   prev=(u,m)
   if u in selected:selected_records[u].append((t,m,r))
   if current_user is not None and u!=current_user:finish_user(current_user,group);group=[]
   current_user=u;group.append((t,m,r))
 finish_user(current_user,group)
 actual={'rows':n,'users':len(users),'rated_movies':len(movies),'min_user_history':min(users.values()),'max_user_history':max(users.values()),
 'min_timestamp':lo,'max_timestamp':hi,'rating_counts':dict(ratings),'relevant_rows_rating_ge4':relevant}
 checks=[]
 for k,v in actual.items():
  assert v==expected['ratings'][k],(k,v,expected['ratings'][k]);checks.append({'check':k,'result':'PASS','observed':v})
 assert regress==0,'Adjacent-pair duplicate test requires verified source sorting'
 findings=json.loads((a.evidence/'findings.json').read_text())
 duplicates=next(f['count'] for f in findings if f['rule']=='repeated_user_movie_pair_excess_rows')
 assert repeat==duplicates;checks.append({'check':'duplicates_by_independent_adjacent_pairs_after_sort_verification','result':'PASS','observed':repeat})
 ordered=sorted(movies.values(),reverse=True);acc=0;head=0
 while acc<.8*n:acc+=ordered[head];head+=1
 assert head==expected['exploratory_full_data_concentration']['movies_to_cover_80pct']
 checks.append({'check':'full_data_80pct_concentration_by_Counter','result':'PASS','observed':head})
 for scenario in expected['exploratory_temporal_scenarios']['scenarios']:
  for key,value in scenario_counts[scenario['minimum_training_history']].items():
   assert value==scenario[key],(scenario,key,value)
 checks.append({'check':'all_users_temporal_scenarios_independent_groupwise_sort','result':'PASS','observed':{str(k):dict(v) for k,v in scenario_counts.items()}})
 cold={k:totals[k] for k in ['train_rows','validation_rows','test_rows']}
 cold.update({'training_observed_movies':len(train_items),'validation_unseen_training_movies':len(set(val_items)-train_items),
 'test_unseen_training_movies':len(set(test_items)-train_items),
 'validation_item_cold_start_rows':sum(v for k,v in val_items.items() if k not in train_items),
 'test_item_cold_start_rows':sum(v for k,v in test_items.items() if k not in train_items),
 'validation_relevant_item_cold_start_rows':sum(v for k,v in valrel_items.items() if k not in train_items),
 'test_relevant_item_cold_start_rows':sum(v for k,v in testrel_items.items() if k not in train_items),
 'training_max_UTC':datetime.datetime.fromtimestamp(train_max,datetime.timezone.utc).isoformat(),
 'validation_min_UTC':datetime.datetime.fromtimestamp(val_min,datetime.timezone.utc).isoformat(),'global_time_overlap':train_max>val_min})
 assert cold==expected['exploratory_temporal_scenarios']['cold_start_80_10_remainder_all_users'],cold
 for key in ['adjacent_equal_user_timestamp','users_with_timestamp_ties']:assert totals[key]==expected['temporal_ties'][key]
 checks.append({'check':'full_temporal_cold_start_and_timestamp_ties','result':'PASS','observed':cold})
 for fn in ['movies.csv','links.csv','tags.csv','genome-scores.csv','genome-tags.csv']:
  # Independent raw byte count only where fields cannot contain embedded newlines.
  if fn in ['genome-scores.csv','links.csv','genome-tags.csv']:
   with (a.raw/fn).open('rb') as f:count=sum(b.count(b'\n') for b in iter(lambda:f.read(8*1024*1024),b''))-1
   assert count==schema[fn]['rows'];checks.append({'check':fn+':newline_count_matches_strict_parser','result':'PASS','observed':count})
 scenarios=[]
 for u,rows in sorted(selected_records.items()):
  rows.sort();nt=len(rows)*8//10;nv=len(rows)//10
  val=rows[nt:nt+nv];test=rows[nt+nv:]
  scenarios.append({'userId':u,'n':len(rows),'train_n':nt,'validation_n':nv,'test_n':len(test),
   'relevant_validation':sum(r[2]>=4 for r in val),'relevant_test':sum(r[2]>=4 for r in test),
   'train_validation_time_tie':rows[nt-1][0]==rows[nt][0],'validation_test_time_tie':rows[nt+nv-1][0]==rows[nt+nv][0]})
 # Export only summaries, never full raw interactions.
 result={'method':'Independent standard-library csv + Counter, all ratings, no audit.py imports; per-user list sorting independently verifies full temporal scenarios; nine users also exported for manual inspection.',
 'checks':checks,'selected_user_scenarios':scenarios,'seconds':time.perf_counter()-start,'all_passed':True,
 'limitations':'Audit feasibility scenarios only; model cost not measured. No evaluation design is frozen.'}
 (a.evidence/'independent_verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
