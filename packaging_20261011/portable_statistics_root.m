function result = portable_statistics(packageRoot, mode)
%PORTABLE_STATISTICS Statistics only, bound to the paper's saved CSV/MAT.
% Check (default) inspects identity/value agreement without resampling.
% Run explicitly recomputes four independent cohorts with unchanged code.
% This entry has received static review only; no runtime verification here.
if nargin < 2, mode = 'Check'; end
mode = char(mode); assert(ismember(mode, {'Check','Run'}), 'pack:mode', 'Use Check or Run.');
root = char(packageRoot);
oldPath = path; oldRng = rng;
cleanupPath = onCleanup(@()path(oldPath)); %#ok<NASGU>
cleanupRng = onCleanup(@()rng(oldRng)); %#ok<NASGU>
source = fullfile(root,'code','frozen','source');
assert(isfolder(source), 'pack:source', 'Frozen source folder is missing.');
addpath(source,'-begin');
clear('study.statistics','repro.phase_statistics','repro.phase_definition',...
    'repro.compare_tables','repro.phase_order','repro.write_text');
for fn = {'study.statistics','repro.phase_statistics','repro.phase_definition',...
        'repro.compare_tables','repro.phase_order','repro.write_text'}
    actual = which(fn{1});
    assert(startsWith(lower(actual), lower([source filesep])), 'pack:shadow', ...
        'Resolved function is outside the frozen source: %s', fn{1});
end
authority = fullfile(root,'evidence','authority_run');
labels = {'main','phase94','phase95','phase96'};
seeds = [930999 941999 951999 961999]; counts = [200 40 40 40];
ids = {{'master_capacity_pi','v2_capacity_adapted','balance_capacity_pi',...
    'static_capacity_ladrc','dynamic_capacity_ladrc'},...
    {'static_capacity_ladrc','dynamic_capacity_ladrc','observer_torque_pi_v1'},...
    {'dynamic_capacity_ladrc','observer_torque_pi_v1','observer_torque_pi_v2_ext'},...
    {'dynamic_capacity_ladrc','observer_torque_pi_v2_ext','capacity_feedforward_v3'}};
metrics = {'angle_rmse_deg','capacity_share_rms_Nm'};
flags = {'numeric_failure','optimization_failure','current_failure','voltage_failure',...
    'speed_failure','tracking_failure','failure'};
inputs = cell(1,4); info = struct('label',{},'csv',{},'pairedMat',{},'N',{},'methods',{},'seed',{});
for phase = 1:4
    if phase == 1
        folder = fullfile(authority,'formal_statistics');
        csvFile = fullfile(authority,'rebuilt_paired_metrics.csv');
    else
        folder = fullfile(authority,'paper',[labels{phase} '_n40']);
        csvFile = fullfile(folder,'paired_metrics_copy.csv');
    end
    pairedFile = fullfile(folder,'paired_data.mat');
    assert(isfile(csvFile) && isfile(pairedFile), 'pack:input', 'Missing %s inputs.', labels{phase});
    S = load(pairedFile,'ids','sample_ids','values','metrics','failure_flags',...
        'bootstrap_seed','bootstrap_replicates');
    requiredMat = {'ids','sample_ids','values','metrics','failure_flags','bootstrap_seed','bootstrap_replicates'};
    assert(all(isfield(S,requiredMat)), 'pack:matFields', 'Incomplete saved statistics identity.');
    assert(isequal(cellstr(string(S.ids(:)))', ids{phase}), 'pack:methods', 'Saved method IDs differ.');
    assert(S.bootstrap_seed == seeds(phase) && S.bootstrap_replicates == 2000, ...
        'pack:seed', 'Saved seed or bootstrap count differs.');
    assert(isequal(cellstr(string(S.metrics(:)))', metrics), 'pack:metrics', 'Saved metric order differs.');
    cases = string(S.sample_ids(:)); N = counts(phase); K = numel(ids{phase});
    assert(numel(cases)==N && numel(unique(cases))==N, 'pack:cases', 'Saved cases are not unique and complete.');
    T = readtable(csvFile,'TextType','string','VariableNamingRule','preserve');
    required = [{'case_id','method_id'} metrics flags];
    assert(height(T)==N*K && all(ismember(required,T.Properties.VariableNames)), ...
        'pack:csvSchema', 'CSV row count or required fields differ.');
    expectedCases = repelem(cases,K);
    expectedMethods = repmat(string(ids{phase}(:)),N,1);
    assert(isequal(string(T.case_id),expectedCases) && isequal(string(T.method_id),expectedMethods), ...
        'pack:pairOrder', 'CSV cases/method order differ from saved paired statistics.');
    assert(isequal(size(S.values),[N K 2]) && isequal(size(S.failure_flags),[N K 7]), ...
        'pack:matShape','Saved primary values or failure flags have unexpected shape.');
    for m = 1:2
        v = T.(metrics{m}); assert(isnumeric(v), 'pack:metricType', 'Primary metric must be numeric.');
        actual = reshape(v,K,N)'; expected = S.values(:,:,m);
        assert(equalNumeric(actual,expected), 'pack:valueMatch', 'CSV primary metric differs from paired MAT.');
    end
    for f = 1:7
        v = T.(flags{f});
        assert((isnumeric(v)||islogical(v)) && all(isfinite(v)) && all(v==0|v==1), ...
            'pack:failureFlag', 'Failure flags must be finite binary scalars.');
        assert(isequal(logical(reshape(v,K,N)'),logical(S.failure_flags(:,:,f))), ...
            'pack:flagMatch', 'CSV failure flag differs from paired MAT.');
    end
    if ismember('physical_failure',T.Properties.VariableNames)
        v=T.physical_failure;
        assert((isnumeric(v)||islogical(v)) && all(isfinite(v)) && all(v==0|v==1),...
            'pack:physicalFlag','Physical failure flag must be finite binary.');
    end
    for name = {'method_summary.csv','paired_comparisons.csv','failure_counts.csv'}
        assert(isfile(fullfile(folder,name{1})), 'pack:reference', 'Reference table missing.');
    end
    inputs{phase}=struct('rows',T,'ids',{ids{phase}},'cases',cases,'folder',folder);
    info(end+1)=struct('label',labels{phase},'csv',csvFile,'pairedMat',pairedFile,...
        'N',N,'methods',K,'seed',seeds(phase)); %#ok<AGROW>
    fprintf('INPUT CHECK %s: N=%d, K=%d, seed=%d\n',labels{phase},N,K,seeds(phase));
end
result = struct('mode',mode,'input_checks','PASS','inputs',info,'outdir','',...
    'simulation_executed',false,'bootstrap_executed',false,...
    'original_raw_sources_verified',false,'complete_original_reproduction','BLOCKED_MISSING_INPUTS');
if strcmp(mode,'Check')
    fprintf('Check complete. No statistics recomputed; original raw-input audit remains unavailable.\n');
    return
end
outputs = fullfile(root,'outputs'); if ~isfolder(outputs),mkdir(outputs);end
[~,nonce] = fileparts(tempname(outputs));
outdir = fullfile(outputs,['statistics_' datestr(now,'yyyymmdd_HHMMSS') '_' nonce]);
assert(~isfolder(outdir),'pack:outputCollision','Output already exists.'); mkdir(outdir);
result.outdir=outdir; result.bootstrap_executed=true;
checks=struct('name',{},'pass',{},'value',{},'criterion',{});
try
    for phase = 1:4
        input=inputs{phase}; destination=fullfile(outdir,labels{phase});
        if phase == 1
            summary=study.statistics(input.rows,input.ids,destination,seeds(phase));
        else
            def=repro.phase_definition(labels{phase});
            assert(isequal(def.ids,input.ids),'pack:definition','Frozen comparison IDs differ.');
            summary=repro.phase_statistics(input.rows,input.ids,def.specs,input.cases,seeds(phase),destination);
        end
        for tableName={'method_summary','failure_counts','paired_comparisons'}
            field=tableName{1}; reference=readtable(fullfile(input.folder,[field '.csv']),...
                'TextType','string','VariableNamingRule','preserve');
            part=repro.compare_tables(summary.(field),reference,[labels{phase} '_' field],1e-9,1e-10);
            checks=[checks part]; %#ok<AGROW>
        end
    end
    writetable(struct2table(checks),fullfile(outdir,'comparison_checks.csv'));
    result.statistics_reference_match=all([checks.pass]);
    save(fullfile(outdir,'portable_result.mat'),'result','checks','-v7');
    assert(result.statistics_reference_match,'pack:comparison','Recomputed tables differ; retained for review.');
    writeText(fullfile(outdir,'SUCCESS.txt'), ...
        'Statistics-only reconstruction matched three saved CSV tables per cohort. No simulation or original raw audit.');
    fprintf('Statistics-only reference comparison PASS: %s\n',outdir);
catch ME
    if ~isempty(checks),writetable(struct2table(checks),fullfile(outdir,'comparison_checks.csv'));end
    writeText(fullfile(outdir,'FAILURE.txt'),getReport(ME,'extended','hyperlinks','off'));
    save(fullfile(outdir,'portable_result_partial.mat'),'result','checks','-v7');
    rethrow(ME)
end
end

function equal=equalNumeric(a,b)
equal=isequal(size(a),size(b)) && isequal(isnan(a),isnan(b)) && isequal(isinf(a),isinf(b));
if ~equal,return;end
finite=isfinite(a)&isfinite(b);
equal=all(a(isinf(a))==b(isinf(b))) && all(abs(a(finite)-b(finite))<=1e-9+1e-10*abs(b(finite)));
end

function writeText(file,text)
fid=fopen(file,'w','n','UTF-8'); assert(fid>=0,'pack:write','Cannot write result log.');
cleanup=onCleanup(@()fclose(fid)); %#ok<NASGU>
fprintf(fid,'%s\n',text);
end
