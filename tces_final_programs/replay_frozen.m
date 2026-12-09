function report=replay_frozen(group,mode,outdir)
% Replay saved configurations, without tuning or changing the frozen inputs.
% smoke: first dynamic trajectory and, if present, its paired static trajectory.
% full: every trajectory in the saved confirmation bundle (can take hours).
if nargin<1,group='N200';end
if nargin<2,mode='smoke';end
root=fileparts(mfilename('fullpath'));
allowed={'N200','PI40','PI_low_grid','pureFF40'};
assert(ismember(group,allowed),'replay:group','Unknown experiment group.');
assert(ismember(mode,{'smoke','full'}),'replay:mode','Use smoke or full.');
if nargin<3
    stamp=datestr(now,'yyyymmdd_HHMMSS');
    outdir=fullfile(root,'output',[group '_' mode '_' stamp]);
end
assert(~isfolder(outdir),'replay:exists','Choose a new output folder; existing results are never overwritten.');
mkdir(outdir);
folder=fullfile(root,'MATLAB',group);
code=fullfile(folder,'code');
old=path;cleanup=onCleanup(@()path(old)); %#ok<NASGU>
addpath(fullfile(code,'source'));
b=load(fullfile(folder,'confirmation_jobs.mat'));
assert(isfield(b,'jobs')&&iscell(b.jobs),'replay:jobs','Missing frozen configuration cells.');
ids=cellfun(@(cfg)string(cfg.method_id),b.jobs,'UniformOutput',true);
names=cellfun(@(cfg)string(cfg.scenario.name),b.jobs,'UniformOutput',true);
if strcmp(mode,'smoke')
    first=find(ids=="dynamic_capacity_ladrc",1);
    assert(~isempty(first));
    paired=find(names==names(first)&ids=="static_capacity_ladrc",1);
    chosen=first;
    if ~isempty(paired),chosen=[paired first];end
else
    chosen=1:numel(b.jobs);
end
expected=readtable(fullfile(folder,'paired_metrics.csv'),'Delimiter',',','TextType','string');
numeric={'angle_rmse_deg','capacity_share_rms_Nm','tau_peak_Nm','motor_speed_peak_rpm',...
         'true_current_excess_peak_A','excess_integral_A_s','observer_rmse_Nm'};
records=struct('index',{},'case_id',{},'method_id',{},'field',{},'actual',{},'frozen',{},'error',{},'tolerance',{},'passed',{});
saved=cell(1,numel(chosen));
for j=1:numel(chosen)
    k=chosen(j);cfg=b.jobs{k};
    fprintf('Replay %s %s %d/%d\n',cfg.scenario.name,cfg.method_id,j,numel(chosen));
    r=pitch.simulate(cfg);
    row=study.evaluate(r);saved{j}=row;
    label=sprintf('%06d_%s_%s',k,cfg.scenario.name,cfg.method_id);
    save(fullfile(outdir,[label '.mat']),'r','row','-v7');
    ix=find(expected.case_id==string(cfg.scenario.name)&expected.method_id==string(cfg.method_id));
    assert(numel(ix)==1,'replay:pair','Expected exactly one frozen CSV row.');
    for f=1:numel(numeric)
        field=numeric{f};
        actual=row.(field);frozen=expected.(field)(ix);
        if ~isfinite(actual)&&~isfinite(frozen),continue;end
        tolerance=1e-8+1e-7*abs(frozen);
        records(end+1)=struct('index',k,'case_id',cfg.scenario.name,'method_id',cfg.method_id,...
            'field',field,'actual',actual,'frozen',frozen,'error',abs(actual-frozen),...
            'tolerance',tolerance,'passed',isfinite(actual)&&abs(actual-frozen)<=tolerance); %#ok<AGROW>
    end
end
writetable(struct2table(records),fullfile(outdir,'numerical_replay_checks.csv'));
% Timing is deliberately excluded: present-day wall time cannot reproduce past OS scheduling.
report=struct('group',group,'mode',mode,'trajectory_count',numel(chosen),...
    'numeric_checks',numel(records),'all_passed',all([records.passed]),...
    'matlab',version,'timing_comparison','Excluded; historical timing remains in frozen CSV and source logs.');
fid=fopen(fullfile(outdir,'replay_report.json'),'w');fwrite(fid,jsonencode(report),'char');fclose(fid);
assert(report.all_passed,'replay:numericalMismatch','Read numerical_replay_checks.csv. Frozen records were not altered.');
disp(report);
end
