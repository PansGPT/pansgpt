import type { QuizAnswer, QuizAttempt } from "@pansgpt/types";
import { z } from "zod";
import { quizAnswerSchema } from "./quiz-answer.ts";
type Draft = { revision: number; answers: QuizAnswer[]; flagged_ids: string[] };
// This tab may recover an unsaved edit after a reload. Server revision still decides eligibility.
const drafts = new Map<string, Draft>();
const prefix = "pansgpt-quiz-draft:";
const key = (scope: string, id: string): string => `${prefix}${scope}:${id}`;
const schema = z.object({
  revision: z.number().int().nonnegative(),
  answers: z.array(quizAnswerSchema).max(25),
  flagged_ids: z.array(z.string()).max(25),
});
function loadDraft(id: string): Draft | undefined {
  const inMemory = drafts.get(id);
  if (inMemory) return inMemory;
  try {
    const value = sessionStorage.getItem(id);
    return value ? schema.parse(JSON.parse(value)) : undefined;
  } catch {
    return undefined;
  }
}
export function readQuizDraft(scope: string, attempt: QuizAttempt): Draft | undefined {
  const draft = loadDraft(key(scope, attempt.id));
  if (
    attempt.status === "in_progress" &&
    draft?.revision === attempt.revision &&
    (!attempt.deadline_at || Date.parse(attempt.server_now) < Date.parse(attempt.deadline_at))
  )
    return draft;
  forgetQuizDraft(scope, attempt.id);
}
export function rememberQuizDraft(scope: string, id: string, draft: Draft): void {
  drafts.set(key(scope, id), draft);
  try {
    sessionStorage.setItem(key(scope, id), JSON.stringify(draft));
  } catch {
    // In-memory navigation recovery still works when browser storage is unavailable.
  }
}
export function forgetQuizDraft(scope: string, id: string): void {
  drafts.delete(key(scope, id));
  try {
    sessionStorage.removeItem(key(scope, id));
  } catch {
    // Browser storage may be disabled.
  }
}
export function confirmQuizDraft(
  scope: string,
  id: string,
  previousRevision: number,
  revision: number,
  signature: string
): void {
  const draft = loadDraft(key(scope, id));
  if (!draft || draft.revision !== previousRevision) return;
  if (JSON.stringify([draft.answers, draft.flagged_ids]) === signature) forgetQuizDraft(scope, id);
  else rememberQuizDraft(scope, id, { ...draft, revision });
}
export function retainQuizDrafts(scope?: string): void {
  const keep = scope ? `${prefix}${scope}:` : null;
  for (const id of drafts.keys()) if (!keep || !id.startsWith(keep)) drafts.delete(id);
  try {
    for (let index = sessionStorage.length - 1; index >= 0; index--) {
      const id = sessionStorage.key(index);
      if (id?.startsWith(prefix) && (!keep || !id.startsWith(keep))) sessionStorage.removeItem(id);
    }
  } catch {
    // Browser storage may be disabled.
  }
}
