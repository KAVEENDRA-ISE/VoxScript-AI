// Match the calendar day shown by the browser, including at UTC midnight.
export function localDay(timestamp) {
  const date = new Date(timestamp);
  return [date.getFullYear(), date.getMonth() + 1, date.getDate()]
    .map(value => String(value).padStart(2, "0")).join("-");
}

export function historyRows(notes, query, day = "", order = "newest") {
  const term = query.trim().toLowerCase();
  const rows = notes.filter(note =>
    (!day || localDay(note.created) === day) &&
    (note.title + " " + note.content).toLowerCase().includes(term)
  );
  const newest = (a, b) => Date.parse(b.created) - Date.parse(a.created);
  const compare = {
    newest,
    oldest: (a, b) => newest(b, a),
    title: (a, b) => a.title.localeCompare(b.title, undefined, {numeric: true, sensitivity: "base"}),
    longest: (a, b) => b.seconds - a.seconds,
    shortest: (a, b) => a.seconds - b.seconds,
  }[order];
  return rows.sort((a, b) => compare(a, b) || newest(a, b));
}
