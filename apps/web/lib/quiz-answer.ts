import { z } from "zod";
import type { QuizAnswer } from "@pansgpt/types";

export const quizOptionId = z.enum(["A", "B", "C", "D", "E"]);
export const quizTruthValues = z.partialRecord(quizOptionId, z.boolean());
export const quizAnswerSchema: z.ZodType<QuizAnswer> = z
  .object({
    question_id: z.string().uuid(),
    selected_option_ids: z.array(quizOptionId),
    truth_values: quizTruthValues,
    text: z.string(),
  })
  .strict();
