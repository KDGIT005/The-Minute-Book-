export type MeetingStatus = 'QUEUED' | 'TRANSCRIBING' | 'SUMMARIZING' | 'INDEXING' | 'DONE' | 'FAILED';

export type IndexStatus = 'NOT_INDEXED' | 'INDEXED' | 'FAILED';

export interface MeetingListItem {
  id: string;
  title: string;
  status: MeetingStatus;
  indexStatus?: IndexStatus | null;
  durationSeconds: number | null;
  createdAt: string;
}

export interface TranscriptSegment {
  id: string;
  speakerLabel: string | null;
  startTime: number;
  endTime: number;
  text: string;
  sequence: number;
}

export interface KeyDecision {
  id: string;
  decision: string;
  context: string | null;
  sourceTimestamp: number | null;
}

export interface ActionItem {
  id: string;
  task: string;
  owner: string | null;
  deadline: string | null;
  priority: 'high' | 'medium' | 'low';
  sourceTimestamp: number | null;
  isComplete: boolean;
}

export interface Chapter {
  id: string;
  title: string;
  startTime: number;
}

export interface MeetingDetail {
  id: string;
  title: string;
  status: MeetingStatus;
  indexStatus?: IndexStatus | null;
  indexedAt?: string | null;
  durationSeconds: number | null;
  summary: string | null;
  createdAt: string;
  transcriptSegments: TranscriptSegment[];
  keyDecisions: KeyDecision[];
  actionItems: ActionItem[];
  chapters: Chapter[];
}

export interface StatusResponse {
  id: string;
  status: MeetingStatus;
}

export interface SearchCitation {
  index: number;
  meetingId: string;
  meetingTitle: string;
  meetingDate: string;
  startSeconds: number;
  endSeconds: number;
  snippet: string;
  similarity: number;
}

export interface SearchRequest {
  question: string;
  meetingIds?: string[] | null;
  dateFrom?: string | null;
  dateTo?: string | null;
  topK?: number;
}

export interface SearchResponse {
  found: boolean;
  answer: string;
  citations: SearchCitation[];
}
