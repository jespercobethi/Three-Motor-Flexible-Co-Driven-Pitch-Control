function result=portable_statistics(packageRoot,mode)
% PORTABLE_STATISTICS Old-paper CSV statistics, never plant simulation.
% STATIC DRAFT: pending final review; not executed in this packaging task.
% Wrapper: paper_statistics() checks; paper_statistics('Run') recomputes.
if nargin<2||isempty(mode),mode='Check';end
mode=validatestring(char(mode),{'Check','Run'});
packageRoot=char(packageRoot);
dataRoot=fullfile(packageRoot,'evidence','authority_run');
sourceRoot=fullfile(packageRoot,'code','frozen','source');
assert(isfolder(dataRoot),'portable:dataRoot','Missing authority_run.');
assert(isfolder(sourceRoot),'portable:sourceRoot','Missing frozen source.');
defs=definitions();tables=cell(1,4);caseIDs=cell(1,4);
result=struct('mode',mode,'ok',false,'executedStatistics',false,...
    'simulationExecuted',false,'outputDir','','stages',struct([]),...
    'scope','CSV statistics only; old original run directories are absent; no full original MAT reproduction');
required={'case_id','method_id','angle_rmse_deg','capacity_share_rms_Nm',...
    'numeric_failure','optimization_failure','current_failure','voltage_failure',...
    'speed_failure','tracking_failure','failure'};
for k=1:4
    d=defs(k);csvPath=fullfile(dataRoot,d.csv);
    matPath=fullfile(dataRoot,d.mat);
    assert(isfile(csvPath)&&isfile(matPath),'portable:input','Missing %s CSV/MAT.',d.label);
    T=readtable(csvPath,'Delimiter',',','TextType','string');
    assert(all(ismember(required,T.Properties.VariableNames)),...
        'portable:fields','Missing required fields in %s.',d.label);
    assert(height(T)==d.N*numel(d.ids),'portable:budget','Wrong row count for %s.',d.label);
    m=load(matPath,'sample_ids','ids','metrics','bootstrap_seed','bootstrap_replicates');
    assert(all(isfield(m,{'sample_ids','ids','metrics','bootstrap_seed','bootstrap_replicates'})),...
        'portable:matFields','Missing frozen statistics identity in %s.',d.label);
    cases=string(m.sample_ids(:));ids=string(d.ids(:));
    assert(isequal(string(m.ids(:)),ids),'portable:methods','Frozen method order differs for %s.',d.label);
    assert(numel(cases)==d.N&&numel(unique(cases))==d.N,...
        'portable:cases','Wrong/duplicate frozen cases for %s.',d.label);
    assert(isequal(string(m.metrics(:)),["angle_rmse_deg";"capacity_share_rms_Nm"]),...
        'portable:metrics','Frozen metric identities differ.');
    assert(isscalar(m.bootstrap_seed)&&m.bootstrap_seed==d.seed&&...
        isscalar(m.bootstrap_replicates)&&m.bootstrap_replicates==2000,...
        'portable:bootstrap','Frozen seed/B differs for %s.',d.label);
    caseOrder=reshape(string(T.case_id),numel(ids),d.N)';
    methodOrder=reshape(string(T.method_id),numel(ids),d.N)';
    assert(isequal(caseOrder,repmat(cases,1,numel(ids)))&&...
        isequal(methodOrder,repmat(ids',d.N,1)),...
        'portable:order','CSV case/method order does not match saved MAT: %s.',d.label);
    for j=3:4
        v=T.(required{j});
        assert(isnumeric(v)&&isreal(v),'portable:metricType','Required metric must be numeric.');
    end
    for j=5:numel(required)
        v=T.(required{j});
        assert((isnumeric(v)||islogical(v))&&all(isfinite(v))&&all(v==0|v==1),...
            'portable:flag','Failure flag must be finite binary.');
    end
    if ismember('physical_failure',T.Properties.VariableNames)
        v=T.physical_failure;
        assert((isnumeric(v)||islogical(v))&&all(isfinite(v))&&all(v==0|v==1),...
            'portable:physicalFlag','Physical flag must be finite binary.');
    end
    for name={'method_summary','failure_counts','paired_comparisons','primary_comparison'}
        assert(isfile(fullfile(dataRoot,d.reference,[name{1} '.csv'])),...
            'portable:reference','Missing frozen %s reference.',name{1});
    end
    tables{k}=T;caseIDs{k}=cases;
    result.stages(k)=struct('label',d.label,'N',d.N,'rows',height(T),...
        'ids',{d.ids},'seed',d.seed,'replicates',2000,'identityChecked',true);
end
needed={' +study/statistics.m',' +repro/phase_statistics.m',...
    ' +repro/phase_order.m',' +repro/write_text.m'};
for k=1:numel(needed)
    assert(isfile(fullfile(sourceRoot,strtrim(needed{k}))),...
        'portable:source','Missing required frozen statistics source.');
end
if strcmp(mode,'Check')
    result.ok=true;
    fprintf('CHECK ONLY: four CSV/MAT identities checked; no statistics, simulation or replay executed.\n');
    return;
end
% Only Run enters statistical functions. Preserve the caller's MATLAB path.
oldPath=path;restorePath=onCleanup(@()path(oldPath)); %#ok<NASGU>
addpath(sourceRoot,'-begin');
clear('study.statistics','repro.phase_statistics','repro.phase_order','repro.write_text');
for name={'study.statistics','repro.phase_statistics','repro.phase_order','repro.write_text'}
    selected=which(name{1});
    assert(~isempty(selected)&&startsWith(lower(strrep(selected,'\','/')),...
        lower([strrep(sourceRoot,'\','/') '/'])),...
        'portable:path','Statistics function resolves outside frozen source: %s.',name{1});
end
stamp=char(datetime('now','Format','yyyyMMdd_HHmmss_SSS'));
out=fullfile(packageRoot,'outputs',['statistics_' stamp]);
assert(~isfolder(out),'portable:outputCollision','Output directory already exists.');
mkdir(out);result.outputDir=out;
try
    comparisons=struct('stage',{},'table',{},'pass',{},'maxAbsoluteDifference',{});
    for k=1:4
        d=defs(k);target=fullfile(out,d.label);mkdir(target);
        if k==1
            s=study.statistics(tables{k},d.ids,target,d.seed);
        else
            s=repro.phase_statistics(tables{k},d.ids,d.specs,caseIDs{k},d.seed,target);
        end
        for name={'method_summary','failure_counts','paired_comparisons'}
            p=fullfile(dataRoot,d.reference,[name{1} '.csv']);
            err=compare_table(s.(name{1}),p);
            comparisons(end+1)=struct('stage',d.label,'table',name{1},...
                'pass',true,'maxAbsoluteDifference',err); %#ok<AGROW>
        end
        paired=s.paired_comparisons;
        mask=string(paired.comparisonKind)=="primary"&...
            string(paired.cohort)=="all_outcomes_finite_pairs";
        primary=paired(mask,:);
        writetable(primary,fullfile(target,'primary_comparison.csv'));
        err=compare_table(primary,fullfile(dataRoot,d.reference,'primary_comparison.csv'));
        comparisons(end+1)=struct('stage',d.label,'table','primary_comparison',...
            'pass',true,'maxAbsoluteDifference',err); %#ok<AGROW>
    end
    result.executedStatistics=true;result.ok=true;result.comparisons=comparisons;
    writetable(struct2table(comparisons),fullfile(out,'reference_comparisons.csv'));
    write_text(fullfile(out,'SUCCESS.txt'),...
        'Four separate frozen-CSV statistical reconstructions matched their references. No simulation/replay executed.');
    write_text(fullfile(out,'run_summary.json'),jsonencode(result));
    fprintf('STATISTICS ONLY PASS: %s\n',out);
catch ME
    result.executedStatistics=true;
    write_text(fullfile(out,'FAILURE.txt'),getReport(ME,'extended','hyperlinks','off'));
    rethrow(ME);
end
end

function defs=definitions()
base=struct('label','','N',0,'ids',{{}},'seed',0,'csv','',...
    'mat','','reference','','specs',struct([]));
defs=repmat(base,1,4);
defs(1).label='n200';defs(1).N=200;defs(1).seed=930999;
defs(1).ids={'master_capacity_pi','v2_capacity_adapted','balance_capacity_pi',...
    'static_capacity_ladrc','dynamic_capacity_ladrc'};
defs(1).csv='rebuilt_paired_metrics.csv';
defs(1).mat=fullfile('formal_statistics','paired_data.mat');
defs(1).reference='paper';
ids94={'static_capacity_ladrc','dynamic_capacity_ladrc','observer_torque_pi_v1'};
ids95={'dynamic_capacity_ladrc','observer_torque_pi_v1','observer_torque_pi_v2_ext'};
ids96={'dynamic_capacity_ladrc','observer_torque_pi_v2_ext','capacity_feedforward_v3'};
allIDs={ids94,ids95,ids96};labels={'phase94','phase95','phase96'};
seeds=[941999 951999 961999];
for k=2:4
    defs(k).label=labels{k-1};defs(k).N=40;defs(k).seed=seeds(k-1);
    defs(k).ids=allIDs{k-1};
    folder=fullfile('paper',[labels{k-1} '_n40']);
    defs(k).csv=fullfile(folder,'paired_metrics_copy.csv');
    defs(k).mat=fullfile(folder,'paired_data.mat');defs(k).reference=folder;
end
defs(2).specs=[pair('primary',ids94{2},ids94{3}),pair('secondary',ids94{2},ids94{1})];
defs(3).specs=[pair('primary',ids95{1},ids95{3}),pair('secondary',ids95{1},ids95{2}),...
    pair('v2_minus_v1',ids95{3},ids95{2})];
defs(4).specs=[pair('primary',ids96{1},ids96{3}),...
    pair('secondary_pure_minus_memory',ids96{3},ids96{2}),...
    pair('secondary_dynamic_minus_memory',ids96{1},ids96{2})];
end
function p=pair(kind,a,b)
p=struct('kind',kind,'methodA',a,'methodB',b);
end

function maxErr=compare_table(actual,path)
% Reference columns/rows are retained. Match scientific identities, not metric sorting.
ref=readtable(path,'Delimiter',',','TextType','string');
assert(all(ismember(ref.Properties.VariableNames,actual.Properties.VariableNames)),...
    'portable:columns','Missing frozen reference column: %s.',path);
assert(height(ref)==height(actual),'portable:referenceRows','Different row count: %s.',path);
if ismember('comparisonKind',ref.Properties.VariableNames)
    keys={'comparisonKind','cohort','metric'};
    if ismember('methodA',ref.Properties.VariableNames)
        keys=[keys {'methodA','methodB'}];
    else
        keys=[keys {'dynamicMethod','comparatorMethod'}];
    end
elseif ismember('metric',ref.Properties.VariableNames)
    keys={'method','metric'};
else
    keys={'method'};
end
index=zeros(height(ref),1);
for r=1:height(ref)
    hit=true(height(actual),1);
    for k=1:numel(keys)
        hit=hit&(string(actual.(keys{k}))==string(ref.(keys{k})(r)));
    end
    found=find(hit);
    assert(numel(found)==1,'portable:referenceIdentity','Missing/duplicate table identity.');
    index(r)=found;
end
assert(numel(unique(index))==height(actual),'portable:referenceDuplicate','Duplicate reference identity.');
actual=actual(index,:);maxErr=0;
for k=1:width(ref)
    name=ref.Properties.VariableNames{k};a=actual.(name);b=ref.(name);
    if isnumeric(a)||islogical(a)
        a=double(a);b=double(b);finite=isfinite(a)&isfinite(b);
        assert(isequal(size(a),size(b))&&isequal(isnan(a),isnan(b))&&...
            isequal(isinf(a),isinf(b))&&all(a(isinf(a))==b(isinf(b))),...
            'portable:specialValues','Nonfinite mismatch in %s.',name);
        diff=abs(a(finite)-b(finite));
        assert(all(diff<=1e-9+1e-10*abs(b(finite))),...
            'portable:numericMismatch','Numerical mismatch in %s (%s).',name,path);
        if ~isempty(diff),maxErr=max(maxErr,max(diff));end
    else
        assert(isequal(string(a),string(b)),...
            'portable:textMismatch','Text/identity mismatch in %s.',name);
    end
end
end
function write_text(path,value)
fid=fopen(path,'w','n','UTF-8');
assert(fid>=0,'portable:write','Cannot write %s.',path);
cleanup=onCleanup(@()fclose(fid)); %#ok<NASGU>
fprintf(fid,'%s',value);
end

