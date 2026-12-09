function outdir=phase96_recover_atomic_20261007(outdir)
% Exact-bundle postprocessing recovery only: no simulation or gain changes.
if nargin<1,outdir='D:\Three motors journal\results\s96_pure_feedforward_full_20261007_175401_272';end
root='D:\Three motors journal';old=path;cleanup=onCleanup(@()path(old)); %#ok<NASGU>
addpath(fullfile(root,'source'));
scriptFile=[mfilename('fullpath') '.m'];snapshot=fullfile(root,'docs','phase96_recovery_20261007.snapshot');
copyfile(scriptFile,snapshot);
scriptManifest=repro.source_manifest({scriptFile,snapshot});
assert(numel(unique(string(scriptManifest.sha256)))==1,'phase96:recoveryScript','Recovery script/snapshot mismatch');
assert(~isfile(fullfile(outdir,'SUCCESS.txt')),'phase96:recoveryAlreadyComplete','Existing success must not be replaced');
nativeFailure=fullfile(outdir,'main_process_native_failure.json');
assert(isfile(nativeFailure),'phase96:nativeFailureRecord','Original native failure record required');
diary(fullfile(outdir,'recovery_run.log'));diaryCleanup=onCleanup(@()diary('off')); %#ok<NASGU>
try
    copyfile(fullfile(outdir,'tests.csv'),fullfile(outdir,'tests_before_recovery.csv'));
    original=readtable(fullfile(outdir,'tests.csv'),'Delimiter',',','TextType','string');
    tests=table2struct(original);tests=tests(:)';for j=1:numel(tests),tests(j).name=char(tests(j).name);tests(j).criterion=char(tests(j).criterion);end
    assert(all([tests.pass]),'phase96:validationNotAccepted','Original preflight/validation gate failed');
    c=load(fullfile(outdir,'paired_configs.mat'),'jobs','labels','N','split','caseIDs','specs');
    f=load(fullfile(outdir,'frozen_selection.mat'),'selected','ids','methods','source_prior','source_phase95','selection_boundary');
    d=repro.phase_definition('phase96');
    assert(c.N==40&&numel(c.jobs)==120&&numel(c.labels)==120&&strcmp(c.split,'phase96_test'),...
        'phase96:recoveryBudget','Frozen 120-job confirmation budget mismatch');
    assert(isequal(f.ids,d.ids)&&isequal(c.specs,d.specs),'phase96:recoveryDefinition','Frozen comparison identities disagree');
    batches=dir(fullfile(outdir,d.batchPattern));batches=batches([batches.isdir]);
    assert(numel(batches)==1,'phase96:recoveryBatch','Exactly one original confirmation batch required');
    batchDir=fullfile(batches.folder,batches.name);b=load(fullfile(batchDir,'jobs.mat'));
    assert(isequal(c.jobs,b.jobs)&&isequal(c.labels,b.labels),'phase96:recoveryJobBundle','Submitted jobs differ from frozen paired cfgs');
    done=dir(fullfile(batchDir,'worker_*_DONE.txt'));failed=dir(fullfile(batchDir,'worker_*_FAILURE.txt'));
    assert(numel(done)==4&&isempty(failed),'phase96:recoveryWorkers','Require original 4/4 worker DONE and no worker FAILURE');
    append('recovery_original_workers_completed',true,numel(done),'original4/4 workers completed; no new worker or simulation launched');
    % Hash the exact frozen inputs before reading or deriving new outputs.
    verify_prefrozen();
    enddir=fullfile(outdir,['code_at_recovery_' char(datetime('now','Format','yyyyMMdd_HHmmss_SSS'))]);mkdir(enddir);
    audit.code_manifest(root,enddir);
    before=readtable(fullfile(outdir,'code_manifest.csv'),'Delimiter',',','TextType','string','VariableNamingRule','preserve');
    after=readtable(fullfile(enddir,'code_manifest.csv'),'Delimiter',',','TextType','string','VariableNamingRule','preserve');
    assert(isequal(before,after),'phase96:recoverySourceChange','D project M source changed since original run start');
    append('recovery_original_source_hashes_identical',true,height(before),'all original start/end D project M hashes identical; external recovery script separately hashed');
    rowPaths=cell(120,1);results=cell(120,1);rawPaths=cell(128,1);
    for k=1:120
        rowPaths{k}=fullfile(batchDir,'rows',sprintf('task_%06d.mat',k));
        assert(isfile(rowPaths{k})&&~isfile(fullfile(batchDir,'rows',sprintf('task_%06d_FAILED.mat',k))),...
            'phase96:recoveryAtomic','Each original job must have exactly one complete atomic row');
        one=load(rowPaths{k},'row','label','job_index');cfg=c.jobs{k};
        assert(one.job_index==k&&strcmp(one.label,c.labels{k})&&strcmp(one.row.case_id,cfg.scenario.name)&&...
            strcmp(one.row.method_id,cfg.method_id),'phase96:recoveryAtomicIdentity','job_index/label/case/method identity mismatch');
        rawPaths{k}=fullfile(outdir,[c.labels{k} '.mat']);assert(isfile(rawPaths{k}),...
            'phase96:recoveryRaw','Original raw trajectory missing');
        results{k}=one.row;
    end
    v=load(fullfile(outdir,'validation_configs.mat'),'jobs','labels');
    assert(numel(v.jobs)==8&&numel(v.labels)==8,'phase96:recoveryValidationBudget','Frozen validation count mismatch');
    for k=1:8,rawPaths{120+k}=fullfile(outdir,[v.labels{k} '.mat']);assert(isfile(rawPaths{120+k}),'phase96:recoveryValidationRaw','Original validation raw missing');end
    append('recovery_all_original_raw_and_atomic_rows_preserved',true,128,'120 confirmation raw+atomic rows and8 validation raw retained; no replay');
    T=repro.phase_order(vertcat(results{:}),f.ids,c.caseIDs);
    metricsPath=fullfile(outdir,'paired_metrics.csv');
    if isfile(metricsPath)
        priorCSV=readtable(metricsPath,'Delimiter',',','TextType','string');
        cross=repro.compare_tables(T,repro.phase_order(priorCSV,f.ids,c.caseIDs),'recovery_existing_csv',1e-9,1e-10);
        assert(all([cross.pass]),'phase96:recoveryExistingCSV','Preexisting CSV disagrees with original atomic rows');
    else,writetable(T,metricsPath);end
    plan=struct('runDir',outdir,'label','phase96','batchDir',batchDir,'rowPaths',{rowPaths},...
        'ids',{f.ids},'caseIDs',string(c.caseIDs(:)));
    e=repro.load_phase(plan);tests=[tests e.checks]; %#ok<AGROW>
    assert(all([e.checks.pass]),'phase96:recoveryCSVConfig','CSV, cfg, submitted jobs or frozen nominal params do not agree');
    % Preserve batch RUNNING metadata and complete aggregation from original rows.
    if ~isfile(fullfile(batchDir,'metadata_before_recovery.json')),copyfile(fullfile(batchDir,'metadata.json'),fullfile(batchDir,'metadata_before_recovery.json'));end
    labels=c.labels;summaryRows=vertcat(results{:});summary=summaryRows; %#ok<NASGU>
    save(fullfile(batchDir,'batch_results.mat'),'results','summary','labels','-v7');
    batchEnd=fullfile(batchDir,'code_at_completion');mkdir(batchEnd);audit.code_manifest(root,batchEnd);
    batchBefore=readtable(fullfile(batchDir,'code_manifest.csv'),'Delimiter',',','TextType','string','VariableNamingRule','preserve');
    batchAfter=readtable(fullfile(batchEnd,'code_manifest.csv'),'Delimiter',',','TextType','string','VariableNamingRule','preserve');
    assert(isequal(batchBefore,batchAfter),'phase96:recoveryBatchSource','Original confirmation batch source hash drift');
    batchMeta=jsondecode(fileread(fullfile(batchDir,'metadata_before_recovery.json')));
    batchMeta.status='COMPLETE_RECOVERED_POSTPROCESSING';batchMeta.numeric_failure_count=sum([summaryRows.numeric_failure]);
    batchMeta.code_unchanged_during_batch=true;batchMeta.completed_UTC=char(datetime('now','TimeZone','UTC'));
    batchMeta.main_process_native_exit_code=-1073740940;
    batchMeta.recovery_mode='exact-bundle postprocessing recovery; original120 atomic rows; no new simulation';
    repro.write_text(fullfile(batchDir,'metadata.json'),jsonencode(batchMeta));
    repro.write_text(fullfile(batchDir,'DONE.txt'),sprintf('120/120 original atomic rows retained; %d numeric failures. Main native process failed; aggregate completed by exact-bundle postprocessing recovery without resimulation.\n',sum([summaryRows.numeric_failure])));
    inputPaths=[rowPaths;{fullfile(outdir,'paired_configs.mat');fullfile(outdir,'frozen_selection.mat');...
        fullfile(outdir,'prefrozen_protocol_inputs.mat');fullfile(outdir,'prefrozen_sha256.csv');...
        fullfile(outdir,'validation.csv');fullfile(outdir,'validation_configs.mat');...
        fullfile(outdir,'tests_before_recovery.csv');fullfile(outdir,'source_snapshot.zip');...
        fullfile(outdir,'code_manifest.csv');fullfile(batchDir,'jobs.mat');...
        fullfile(batchDir,'metadata_before_recovery.json');nativeFailure;snapshot}];
    writetable(repro.source_manifest(inputPaths),fullfile(outdir,'recovery_input_manifest.csv'));
    writetable(repro.source_manifest(rawPaths),fullfile(outdir,'raw_trajectory_sha256.csv'));
    summary=repro.phase_statistics(e.rows,f.ids,c.specs,c.caseIDs,961999,outdir); %#ok<NASGU>
    save(fullfile(outdir,'summary.mat'),'summary','-v7');
    append('confirmation120_attempts_retained',height(e.rows)==120,height(e.rows),'original40 cases x3 methods retained; zero new simulations');
    nonfinite=~isfinite(e.rows.angle_rmse_deg)|~isfinite(e.rows.capacity_share_rms_Nm);
    append('confirmation_nonfinite_explicit',all(~nonfinite|e.rows.numeric_failure),sum(nonfinite),...
        'nonfinite required outcomes flagged numerical; full failure denominator kept');
    append('confirmation_no_numeric_failure',~any(e.rows.numeric_failure),sum(e.rows.numeric_failure),...
        'finite physical/tracking/optimization failures remain outcomes; no significance gate');
    verify_prefrozen();
    finish=readtable(fullfile(enddir,'code_manifest.csv'),'Delimiter',',','TextType','string','VariableNamingRule','preserve');
    assert(isequal(before,finish),'phase96:recoveryFinishSource','Final source manifest drift');
    repro.write_text(fullfile(outdir,'source_freeze_verified.txt'),...
        'Original full start/end D project M hashes identical. Recovered from complete original atomic rows only; external recovery script separately hashed.');
    writetable(struct2table(tests),fullfile(outdir,'tests.csv'));
    assert(all([tests.pass]),'phase96:recoveryAcceptance','At least one original/recovery check failed; no SUCCESS generated');
    meta=struct('version',version,'stage','Phase96 memory-free capacity feedforward v3 confirmation',...
        'timestamp_UTC',char(datetime('now','TimeZone','UTC')),'passed',sum([tests.pass]),'total',numel(tests),...
        'source_S6',f.source_prior,'source_phase95',f.source_phase95,'training_attempts',0,...
        'validation_attempts',8,'paired_N',40,'paired_attempts',120,'ids',{f.ids},'specs',c.specs,...
        'bootstrap_seed',961999,'bootstrap_replicates',2000,'failure_count',sum(e.rows.failure),...
        'numeric_failure_count',sum(e.rows.numeric_failure),'primary_comparison','dynamic minus pure feedforward v3',...
        'original_main_process_native_exit_code',-1073740940,'original_main_native_failure_record','main_process_native_failure.json',...
        'recovered',true,'recovery_mode','exact-bundle postprocessing recovery',...
        'recovery_new_simulations',0,'recovery_script_file',scriptFile,'recovery_script_snapshot',snapshot,...
        'recovery_script_sha256',char(scriptManifest.sha256(1)),...
        'scientific_boundary','new separate N40; no pooling/retuning; marginal intervals; hypothetical model; previous command only for slew; old v2 memory retained');
    repro.write_text(fullfile(outdir,'metadata.json'),jsonencode(meta));
    report(summary,meta);
    repro.write_text(fullfile(outdir,'SUCCESS.txt'),sprintf('Phase96 %d/%d numerical/protocol/recovery PASS; %d/120 observed failures retained. exact-bundle postprocessing recovery after original main native exit -1073740940; 120 original atomic rows, zero resimulations.\n',...
        sum([tests.pass]),numel(tests),sum(e.rows.failure)));
    repro.write_text(fullfile(root,'results','LATEST_S96_PURE_FF.txt'),outdir);
    fprintf('FINAL Phase96 RECOVERED %d/%d PASS; failures=%d/120; resimulations=0; %s\n',sum([tests.pass]),numel(tests),sum(e.rows.failure),outdir);
    disp(summary.paired_comparisons(strcmp(summary.paired_comparisons.cohort,'all_outcomes_finite_pairs'),:));
catch ME
    repro.write_text(fullfile(outdir,'RECOVERY_FAILURE.txt'),getReport(ME,'extended','hyperlinks','off'));rethrow(ME);
end
    function append(name,pass,value,criterion)
        tests(end+1)=struct('name',name,'pass',logical(pass),'value',value,'criterion',criterion);
        fprintf('CHECK %s: %d (%.8g)\n',name,pass,value);
    end
    function verify_prefrozen()
        expected=readtable(fullfile(outdir,'prefrozen_sha256.csv'),'Delimiter',',','TextType','string');
        files=cellfun(@(x)fullfile(outdir,x),cellstr(expected.file),'UniformOutput',false);
        actual=repro.source_manifest(files);
        for z=1:height(expected)
            match=strcmp(actual.path,fullfile(outdir,expected.file(z)));
            assert(sum(match)==1&&actual.sha256(match)==expected.sha256(z),'phase96:recoveryPrefrozenSHA','Prefrozen protocol/cfg/source artifact SHA mismatch');
        end
        afterHashes=expected;writetable(afterHashes,fullfile(outdir,'prefrozen_sha256_after.csv'));
    end
    function report(s,m)
        fid=fopen(fullfile(outdir,'phase96_report.md'),'w');assert(fid>=0,'phase96:recoveryReport','Cannot write report');closer=onCleanup(@()fclose(fid)); %#ok<NASGU>
        fprintf(fid,'# Phase96：纯报告能力份额前馈独立确认\n\n');
        fprintf(fid,'纯前馈 v3 无分配积分/回算记忆；上一指令只用于变化率约束。共同 LADRC/观测/上层短缺回算冻结。零训练，8 个新验证，四类各 10 个独立确认样本，三方法 120 条；不与旧 N=200/94/95 样本合并。\n\n');
        fprintf(fid,'原主进程在确认期间原生退出 −1073740940。原四 worker 继续完成120/120原子行、4/4DONE、0workerFAIL。保留原日志和失败JSON，采用 **exact-bundle postprocessing recovery** 汇总；零条重仿、零参数修改。原 cfg/jobs/CSV 身份和原预冻结SHA及D工程M源码前后哈希均核对通过。恢复脚本SHA：`%s`。\n\n',m.recovery_script_sha256);
        fprintf(fid,'B=2000，seed961999，methodA − methodB；区间是未校正多重比较的边际95%%。\n\n|类别|A − B|指标|平均差|95%%区间|有限对/分母|A更差|\n|---|---|---|---:|---|---|---:|\n');
        tab=s.paired_comparisons;ix=find(strcmp(tab.cohort,'all_outcomes_finite_pairs'));
        for z=ix'
            fprintf(fid,'|%s|%s − %s|%s|%.12g|[%.12g, %.12g]|%d/%d|%d|\n',...
                tab.comparisonKind{z},tab.methodA{z},tab.methodB{z},tab.metric{z},tab.meanDifference(z),...
                tab.ciLower95(z),tab.ciUpper95(z),tab.finitePairs(z),tab.denominatorN(z),tab.aWorseCount(z));
        end
        fprintf(fid,'\n记录失败 %d/120，数值失败 %d/120；有限物理/跟踪/优化失败保留。共同可行子集仅为条件性次要结果。软件零失败不解释为工程失效率。旧Phase95数据只代表零转矩误差增益且保留回算记忆的v2_ext，不能改称纯前馈。不得把完整差异单归因精确ZOH，或推导跟踪额外优势、硬实时、全程不越流、容错、节能或寿命效果。\n',m.failure_count,m.numeric_failure_count);
    end
end

