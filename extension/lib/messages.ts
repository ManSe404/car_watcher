import type { Capture } from './extract';

// The shapes the host answers with (AdSummary, IngestResult, WorkTask, WorkBatch, TaskFailure, RunProgress,
// WorkStatus) are generated from service/src/carwatch/models.py into ./generated/replies.ts; this module adds
// the messages that never leave the extension and the envelope around a host reply.
import type { IngestResult, TaskFailure, WorkStatus } from './generated/replies';

export type {
  AdSummary,
  IngestResult,
  PriceChange,
  RunProgress,
  TaskFailure,
  WorkBatch,
  WorkStatus,
  WorkTask,
} from './generated/replies';

/** offline: Chrome could not start the host (not installed, crashed); rejected: the host answered with an error. */
export type ServiceErrorKind = 'offline' | 'rejected';

export type CaptureResponse =
  | { ok: true; result: IngestResult }
  | { ok: false; kind: ServiceErrorKind; error: string; queued: boolean };

export interface Stats {
  captures: number;
  today: { date: string; captures: number };
  lastCaptureAt: string | null;
  lastError: { at: string; message: string } | null;
}

export interface StatusResponse {
  service: { ok: true; ads: number; captures: number } | { ok: false; kind: ServiceErrorKind; error: string };
  work: WorkStatus | null;
  workerActive: boolean;
  stats: Stats;
  queued: number;
}

export type Message =
  | { type: 'capture'; capture: Capture; warnings: string[] }
  | { type: 'drift'; error: string; pageUrl: string }
  | { type: 'status' }
  | { type: 'flush' }
  | WorkMessage;

export type FailureReason = TaskFailure['reason'];

export type Result<T> = { ok: true; value: T } | { ok: false; kind: ServiceErrorKind; error: string };

export type WorkMessage =
  | { type: 'work-next' }
  | { type: 'work-fail'; taskId: number; failure: TaskFailure }
  | { type: 'work-done'; reason: string }
  | { type: 'start-run'; kind: 'full' | 'search'; pageUrl?: string }
  | { type: 'pause'; hours: number }
  | { type: 'auto'; enabled: boolean };

// ---- native messaging host (service/src/carwatch/host.py: HostRequest, Host.handle) ------------------------

export type HostRequest =
  | { type: 'status' }
  | { type: 'capture'; capture: Capture }
  | { type: 'work-next'; limit: number }
  | { type: 'work-fail'; task_id: number; failure: TaskFailure }
  | { type: 'start-run'; kind: 'full' | 'search'; page_url: string | null }
  | { type: 'pause'; hours: number }
  | { type: 'auto'; enabled: boolean };

/** retry: the request was fine but the host failed (e.g. a locked database); worth sending again later. */
export type HostReply<T> = { ok: true; value: T } | { ok: false; error: string; retry: boolean };
