import React from "react";

export default function ClauseHighlighter({ text, highlight }) {
  if (!highlight) return text;
  // Python's offsets are Unicode code points. JavaScript string indices are UTF-16.
  const chars = Array.from(text);
  const [start, end] = highlight;
  return (
    <>
      {chars.slice(0, start).join("")}
      <mark>{chars.slice(start, end).join("")}</mark>
      {chars.slice(end).join("")}
    </>
  );
}
