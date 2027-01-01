"""Extract literal source spans with the SQuAD 2 RoBERTa reader."""

from dataclasses import dataclass

import torch
from transformers import AutoModelForQuestionAnswering, AutoTokenizer


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    confidence: float


class Reader:
    def __init__(self, path):
        self.tokenizer = AutoTokenizer.from_pretrained(
            path, local_files_only=True, use_fast=True
        )
        self.model = AutoModelForQuestionAnswering.from_pretrained(
            path, local_files_only=True
        ).eval()

    @torch.inference_mode()
    def read(self, question, contexts):
        batch = self.tokenizer(
            [question] * len(contexts),
            contexts,
            padding=True,
            return_offsets_mapping=True,
            return_tensors="pt",
        )
        offsets = batch.pop("offset_mapping")
        logits = self.model(**batch)
        predictions = []
        for i, text in enumerate(contexts):
            # Only the second sequence and the no-answer token (CLS) are valid.
            positions = [0] + [
                j for j, part in enumerate(batch.sequence_ids(i)) if part == 1
            ]
            start = logits.start_logits[i, positions].softmax(0)
            end = logits.end_logits[i, positions].softmax(0)
            null = float(start[0] * end[0])
            joint = torch.outer(start[1:], end[1:]).triu().tril(47)
            if not joint.numel() or joint.max().item() <= null:
                predictions.append(None)
                continue
            a, b = divmod(int(joint.argmax()), joint.shape[1])
            left = int(offsets[i, positions[a + 1], 0])
            right = int(offsets[i, positions[b + 1], 1])
            while left < right and text[left].isspace():
                left += 1
            while right > left and text[right - 1].isspace():
                right -= 1
            predictions.append(
                Span(left, right, float(joint[a, b])) if right > left else None
            )
        return predictions
