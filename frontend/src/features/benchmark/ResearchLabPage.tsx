import { FlaskConical } from 'lucide-react';
import { useState } from 'react';
import { PageHeader, StatusLabel, Tabs } from '../../shared/components';
import { useBenchmarkData } from './api/useBenchmarkData';
import { StudyPanel } from './components/StudyPanel';
import { STUDIES, type TaskId } from './model/studies';
import './ResearchLabPage.css';

export default function ResearchLabPage() {
  const { data, retry } = useBenchmarkData();
  const [taskId, setTaskId] = useState<TaskId>(STUDIES[0].id);
  const [groupByTask, setGroupByTask] = useState<Partial<Record<TaskId, string>>>({});

  return (
    <>
      <PageHeader
        eyebrow={
          <StatusLabel tone="info" icon={<FlaskConical aria-hidden="true" />}>
            Offline benchmark
          </StatusLabel>
        }
        title="Research Lab"
        description="Compare how movement models perform on participants held out of training."
      />

      <div className="rv-lab">
        <p className="rv-lab-scope">
          <strong>Benchmark overview.</strong> Only approved aggregate results are available to evaluators.
          Not validated for clinical use. Offline results never affect your session feedback.
        </p>

        <Tabs
          label="Study"
          value={taskId}
          onChange={(id) => setTaskId(id as TaskId)}
          items={STUDIES.map((study) => ({
            id: study.id,
            label: `${study.shortName} · ${study.title}`,
            content: (
              <StudyPanel
                study={study}
                data={data}
                onRetry={retry}
                selectedGroupKey={groupByTask[study.id] ?? null}
                onSelectGroup={(key) => setGroupByTask((prev) => ({ ...prev, [study.id]: key }))}
              />
            ),
          }))}
        />
      </div>
    </>
  );
}
