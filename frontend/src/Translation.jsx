import React, { useState, useEffect, useRef } from "react";
import { Languages, Copy, Download, X } from "lucide-react";

export default function Translation({ text, busy }) {
  const [result, setResult] = useState(""),
    [notice, setNotice] = useState(""),
    [waiting, setWaiting] = useState(false);
  const request = useRef(null);
  function clear() {
    request.current?.abort();
    request.current = null;
    setWaiting(false);
    setNotice("");
    setResult("");
  }
  useEffect(() => {
    clear();
    return () => request.current?.abort();
  }, [text]);
  async function translate() {
    clear();
    const controller = new AbortController();
    request.current = controller;
    setWaiting(true);
    try {
      const response = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
        signal: controller.signal,
      });
      const data = await response.json();
      if (!response.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Check the transcript and try again.",
        );
      if (request.current === controller) setResult(data.english);
    } catch (e) {
      if (!controller.signal.aborted) setNotice(e.message);
    } finally {
      if (request.current === controller) setWaiting(false);
    }
  }
  return (
    <div className="english">
      <div className="row">
        <button
          className="translate"
          disabled={busy || waiting || !text.trim()}
          onClick={translate}
        >
          <Languages />
          {waiting ? "Translating…" : "Translate to English"}
        </button>
        {(waiting || result) && (
          <button aria-label="Close translation" onClick={clear}>
            <X />
          </button>
        )}
      </div>
      <div role="status">
        {waiting
          ? "First use downloads the model to the server. This may take a few minutes."
          : notice}
      </div>
      {result && (
        <div className="translated">
          <div className="row">
            <h3>English translation</h3>
            <div className="tools">
              <button
                aria-label="Copy English"
                onClick={() =>
                  navigator.clipboard
                    .writeText(result)
                    .then(() => setNotice("English copied"))
                    .catch(() =>
                      setNotice("Select the English text to copy it."),
                    )
                }
              >
                <Copy />
              </button>
              <a
                aria-label="Download English"
                download="english-translation.txt"
                href={
                  "data:text/plain;charset=utf-8," + encodeURIComponent(result)
                }
              >
                <Download />
              </a>
            </div>
          </div>
          <p lang="en">{result}</p>
          <span>Preview only · Your original stays in history.</span>
        </div>
      )}
    </div>
  );
}
