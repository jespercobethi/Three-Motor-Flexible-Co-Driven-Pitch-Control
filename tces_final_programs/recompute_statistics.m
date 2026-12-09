function report=recompute_statistics(outdir)
% Reproduce the saved paired bootstrap arithmetic without rerunning the plant.
% Original twister seeds, N-by-2000 common draws and type-7 quantiles are kept.
root=fileparts(mfilename('fullpath'));
if nargin<1,outdir=fullfile(root,'output',['statistics_' datestr(now,'yyyymmdd_HHMMSS')]);end
assert(~isfolder(outdir),'stats:exists','Choose a new output folder.');mkdir(outdir);
groups={'N200','PI40','PI_low_grid','pureFF40'};
checks=struct('experiment',{},'methodA',{},'methodB',{},'metric',{},'field',{},...
    'recomputed',{},'frozen',{},'error',{},'tolerance',{},'passed',{});
old=rng;restore=onCleanup(@()rng(old)); %#ok<NASGU>
for g=1:numel(groups)
    group=groups{g};folder=fullfile(root,'MATLAB',group);
    rows=readtable(fullfile(folder,'paired_metrics.csv'),'Delimiter',',','TextType','string');
    frozen=readtable(fullfile(folder,'paired_comparisons.csv'),'Delimiter',',','TextType','string');
    cases=unique(rows.case_id,'stable');N=numel(cases);B=2000;
    seeds=unique(frozen.bootstrapSeed);assert(numel(seeds)==1);
    rng(seeds,'twister');uniform=rand(N,B);indices=1+floor(N*uniform);
    for j=1:height(frozen)
        if ismember('cohort',frozen.Properties.VariableNames)&&frozen.cohort(j)~="all_outcomes_finite_pairs",continue;end
        if ismember('methodA',frozen.Properties.VariableNames)
            a=frozen.methodA(j);b=frozen.methodB(j);
        else
            a=frozen.dynamicMethod(j);b=frozen.comparatorMethod(j);
        end
        metric=char(frozen.metric(j));delta=zeros(N,1);
        for k=1:N
            ia=rows.case_id==cases(k)&rows.method_id==a;
            ib=rows.case_id==cases(k)&rows.method_id==b;
            assert(sum(ia)==1&&sum(ib)==1,'stats:pair','Pair identity mismatch.');
            delta(k)=rows.(metric)(ia)-rows.(metric)(ib);
        end
        assert(all(isfinite(delta)),'stats:finite','Unexpected nonfinite pair; do not silently drop it.');
        boot=mean(delta(indices),1)';ci=quantile7(boot,[.025 .975]);values=[mean(delta),ci];
        fields={'meanDifference','ciLower95','ciUpper95'};
        for k=1:numel(fields)
            field=fields{k};target=frozen.(field)(j);tol=1e-9+abs(target)*1e-10;
            checks(end+1)=struct('experiment',group,'methodA',char(a),'methodB',char(b),...
                'metric',metric,'field',field,'recomputed',values(k),'frozen',target,...
                'error',abs(values(k)-target),'tolerance',tol,'passed',abs(values(k)-target)<=tol); %#ok<AGROW>
        end
    end
end
writetable(struct2table(checks),fullfile(outdir,'bootstrap_reproduction_checks.csv'));
report=struct('experiments',4,'checks',numel(checks),'all_passed',all([checks.passed]),...
    'replicates',2000,'matlab',version,'simulation_rerun',false,'frozen_inputs_modified',false);
fid=fopen(fullfile(outdir,'bootstrap_reproduction_report.json'),'w');fwrite(fid,jsonencode(report),'char');fclose(fid);
assert(report.all_passed,'stats:mismatch','Read bootstrap_reproduction_checks.csv.');disp(report);
end

function q=quantile7(v,p)
v=sort(v(:));n=numel(v);q=zeros(size(p));
for j=1:numel(p)
    pos=1+(n-1)*p(j);lo=floor(pos);hi=ceil(pos);
    q(j)=v(lo)+(pos-lo)*(v(hi)-v(lo));
end
end
