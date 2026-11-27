/* A small Markdown subset for untrusted chat answers. No HTML, links or assets. */
(() => {
  "use strict";

  const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  const toneNames = new Set(["positive", "negative", "warning", "info", "muted"]);
  const fence = (line) => /^ {0,3}(`{3,}|~{3,})\s*([\w+-]*).*$/u.exec(line);
  const heading = (line) => /^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$/u.exec(line);
  const listItem = (line) => /^( {0,24})([-+*]|\d{1,9}[.)])\s+(.+)$/u.exec(line);
  const isRule = (line) => /^ {0,3}(?:(?:\*\s*){3,}|(?:-\s*){3,}|(?:_\s*){3,})$/u.test(line);

  function bracketPairs(text) {
    const pairs = new Map(), open = [];
    for (let index = 0; index < text.length; index++) {
      if (text[index] === "\\") { index++; continue; }
      if (text[index] === "`") {
        const run = /^`+/u.exec(text.slice(index))[0];
        const end = text.indexOf(run, index + run.length);
        index = end === -1 ? index + run.length - 1 : end + run.length - 1;
      } else if (text[index] === "[") open.push(index);
      else if (text[index] === "]" && open.length) pairs.set(open.pop(), index);
    }
    return pairs;
  }

  function inline(text, options, depth = 0) {
    if (depth > 8) return escapeHtml(text).replaceAll("\n", "<br>");
    let output = "", plain = "", index = 0;
    const pairs = text.includes(":") && text.includes("[") ? bracketPairs(text) : new Map();
    const flush = () => { output += escapeHtml(plain).replaceAll("\n", "<br>"); plain = ""; };
    while (index < text.length) {
      const char = text[index];
      if (char === "\\" && /[\\`*_{}[\]()#+.!|:>-]/u.test(text[index + 1] || "")) {
        plain += text[index + 1]; index += 2; continue;
      }
      if (char === "`") {
        const run = /^`+/u.exec(text.slice(index))[0];
        const end = text.indexOf(run, index + run.length);
        if (end !== -1) {
          flush(); output += `<code>${escapeHtml(text.slice(index + run.length, end))}</code>`;
          index = end + run.length; continue;
        }
        plain += run; index += run.length; continue;
      }
      if (char === ":") {
        const marker = /^:(positive|negative|warning|info|muted)\[/u.exec(text.slice(index, index + 12));
        if (marker && toneNames.has(marker[1])) {
          const start = index + marker[0].length;
          const end = pairs.get(start - 1);
          if (end !== undefined) {
            flush();
            const label = options.tones[marker[1]];
            output += `<span class="assistant-tone assistant-tone-${marker[1]}" title="${escapeHtml(label)}">${inline(text.slice(start, end), options, depth + 1)}</span>`;
            index = end + 1; continue;
          }
        }
      }
      if (char === "*" || char === "_") {
        const delimiter = text.startsWith(char + char, index) ? char + char : char;
        const start = index + delimiter.length;
        const end = text.indexOf(delimiter, start);
        const intraword = char === "_" && /[\p{L}\p{N}]/u.test(text[index - 1] || "");
        if (!intraword && end > start && !/^\s|\s$/u.test(text.slice(start, end))) {
          flush();
          const tag = delimiter.length === 2 ? "strong" : "em";
          output += `<${tag}>${inline(text.slice(start, end), options, depth + 1)}</${tag}>`;
          index = end + delimiter.length; continue;
        }
      }
      plain += char; index++;
    }
    flush(); return output;
  }

  function tableCells(line) {
    const source = line.trim();
    let buffer = "", codeTicks = 0;
    const cells = [];
    for (let index = 0; index < source.length; index++) {
      const char = source[index];
      if (char === "\\" && index + 1 < source.length) {
        buffer += source[index + 1] === "|" ? "|" : char + source[index + 1];
        index++; continue;
      }
      if (char === "`") {
        const run = /^`+/u.exec(source.slice(index))[0];
        codeTicks = !codeTicks ? run.length : codeTicks === run.length ? 0 : codeTicks;
        buffer += run; index += run.length - 1; continue;
      }
      if (char === "|" && !codeTicks) { cells.push(buffer.trim()); buffer = ""; }
      else buffer += char;
    }
    cells.push(buffer.trim());
    if (source.startsWith("|") && cells[0] === "") cells.shift();
    if (source.endsWith("|") && cells.at(-1) === "") cells.pop();
    return cells;
  }

  function tableDefinition(lines, index) {
    if (!lines[index]?.includes("|") || !lines[index + 1]) return null;
    const headers = tableCells(lines[index]);
    const separators = tableCells(lines[index + 1]);
    if (!headers.length || headers.length !== separators.length || !separators.every((cell) => /^:?-{3,}:?$/u.test(cell))) return null;
    return { headers, alignments: separators.map((cell) => cell.startsWith(":") && cell.endsWith(":") ? "center" : cell.endsWith(":") ? "right" : cell.startsWith(":") ? "left" : "start") };
  }

  function prettyJson(source) {
    if (source.length > 200_000) return source;
    try { JSON.parse(source); } catch { return source; }
    // Indent lexically: JSON.parse validates syntax but its rounded Number values
    // are never serialized. Number tokens and quoted strings remain byte-for-byte.
    let output = "", depth = 0, quoted = false, escaped = false, previous = "";
    const indent = () => "  ".repeat(Math.max(0, depth));
    for (let index = 0; index < source.length; index++) {
      const char = source[index];
      if (quoted) {
        output += char;
        if (escaped) escaped = false;
        else if (char === "\\") escaped = true;
        else if (char === '"') quoted = false;
        continue;
      }
      if (/\s/u.test(char)) continue;
      if (char === '"') { quoted = true; output += char; previous = char; continue; }
      if (char === "{" || char === "[") {
        output += char; depth++;
        if (depth > 64) return source;
        const next = /\S/u.exec(source.slice(index + 1))?.[0];
        if (next !== (char === "{" ? "}" : "]")) output += "\n" + indent();
      } else if (char === "}" || char === "]") {
        depth--;
        if (previous !== (char === "}" ? "{" : "[")) output += "\n" + indent();
        output += char;
      } else if (char === ",") output += ",\n" + indent();
      else if (char === ":") output += ": ";
      else output += char;
      previous = char;
      if (output.length > Math.min(1_000_000, source.length * 8 + 1024)) return source;
    }
    return output;
  }


  const chartUnits = new Set(["amount", "price", "percent", "count", "shares"]);
  const chartCurrencies = (() => {
    try { return new Set(Intl.supportedValuesOf("currency")); }
    catch { return new Set(["ILS", "USD", "EUR"]); }
  })();
  function chartDefinition(raw) {
    if (raw.length > 16_384) return null;
    let value;
    try { value = JSON.parse(raw); } catch { return null; }
    if (!value || Array.isArray(value) || typeof value !== "object"
        || Object.keys(value).sort().join(",") !== "currency,labels,title,type,unit,values"
        || !["bar", "line"].includes(value.type) || !chartUnits.has(value.unit)
        || typeof value.title !== "string" || !value.title.trim() || value.title.length > 120
        || !Array.isArray(value.labels) || !value.labels.length || value.labels.length > 40
        || !value.labels.every(label => typeof label === "string" && label.trim() && label.length <= 80)
        || new Set(value.labels).size !== value.labels.length
        || !Array.isArray(value.values) || value.values.length !== value.labels.length
        || !value.values.every(number => number === null || typeof number === "number" && Number.isFinite(number) && Math.abs(number) <= 1e15)
        || !value.values.some(number => number !== null)) return null;
    if (["amount", "price"].includes(value.unit) ? typeof value.currency !== "string" || !chartCurrencies.has(value.currency) : value.currency !== null) return null;
    if (value.unit === "count" && !value.values.every(number => number === null || Number.isSafeInteger(number) && number >= 0)) return null;
    // Retain source number tokens in the table rather than rounding financial
    // precision through JSON.stringify. The tokenizer follows top-level keys.
    const tokens = raw.match(/"(?:\\.|[^"\\])*"|true|false|null|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?|[{}\[\]:,]/gu) || [];
    let depth = 0, tableTokens = null;
    for (let index = 0; index < tokens.length; index++) {
      const token = tokens[index];
      if (depth === 1 && token.startsWith('"') && JSON.parse(token) === "values" && tokens[index + 1] === ":" && tokens[index + 2] === "[") {
        tableTokens = [];
        for (let cursor = index + 3; cursor < tokens.length && tokens[cursor] !== "]"; cursor++) if (tokens[cursor] !== ",") tableTokens.push(tokens[cursor]);
        break;
      }
      if (token === "{" || token === "[") depth++;
      if (token === "}" || token === "]") depth--;
    }
    if (!tableTokens || tableTokens.length !== value.values.length
        || tableTokens.some((token, index) => token === "null" ? value.values[index] !== null : Number(token) !== value.values[index])) return null;
    const rows = value.labels.map((label, index) => ({label, value: value.values[index], token: tableTokens[index]}));
    if (value.type === "line") {
      for (const row of rows) {
        if (!/^\d{4}-\d{2}-\d{2}$/u.test(row.label)) return null;
        row.date = Date.parse(row.label + "T00:00:00Z");
        if (!Number.isFinite(row.date) || new Date(row.date).toISOString().slice(0, 10) !== row.label) return null;
      }
      if (rows.some((row, index) => index && row.date <= rows[index - 1].date)) return null;
    }
    return {...value, rows};
  }

  function chart(raw, options) {
    const data = chartDefinition(raw);
    if (!data) return `<p class="assistant-chart-notice">${escapeHtml(options.chartFallback)}</p><div class="assistant-code-block"><pre tabindex="0" role="region" aria-label="${escapeHtml(options.codeLabel)}" dir="ltr"><code>${escapeHtml(prettyJson(raw))}</code></pre></div>`;
    const unit = options.units[data.unit] + (data.currency ? ` · ${options.currencyLabel(data.currency)}` : "");
    const width = 680, height = 270, left = 86, right = 22, top = 18, bottom = 218;
    const numbers = data.values.filter(number => number !== null);
    let low = Math.min(...numbers), high = Math.max(...numbers);
    if (data.type === "bar") { low = Math.min(0, low); high = Math.max(0, high); }
    if (low === high) { if (data.type === "bar") high = 1; else { const pad = Math.max(Math.abs(low) * .05, 1); low -= pad; high += pad; } }
    const y = number => bottom - (number - low) / (high - low) * (bottom - top);
    const x = (row, index) => data.type === "line"
      ? left + (row.date - data.rows[0].date) / (data.rows.at(-1).date - data.rows[0].date || 1) * (width - left - right)
      : left + (index + .5) / data.rows.length * (width - left - right);
    const numberLabel = number => new Intl.NumberFormat(options.locale, {maximumSignificantDigits: 5}).format(number);
    const label = row => data.type === "line" ? row.label.split("-").reverse().join("/") : row.label;
    const grid = [0, .5, 1].map(fraction => { const value = low + (high - low) * fraction; return `<line class="assistant-chart-grid" x1="${left}" x2="${width-right}" y1="${y(value)}" y2="${y(value)}"/><text x="${left-8}" y="${y(value)+4}" text-anchor="end">${escapeHtml(numberLabel(value))}</text>`; }).join("");
    let marks = "";
    if (data.type === "line") {
      let next = "M";
      const path = data.rows.map((row, index) => { if (row.value === null) { next = "M"; return ""; } const segment = `${next}${x(row,index)},${y(row.value)}`; next = "L"; return segment; }).join(" ");
      marks += `<path class="assistant-chart-line" d="${path}"/>`;
      marks += data.rows.filter(row => row.value !== null).map(row => `<circle class="assistant-chart-point" cx="${x(row, data.rows.indexOf(row))}" cy="${y(row.value)}" r="3"/>`).join("");
    } else {
      const barWidth = Math.min(70, (width - left - right) / data.rows.length * .7);
      marks = data.rows.map((row, index) => row.value === null ? "" : `<rect class="assistant-chart-bar" x="${x(row,index)-barWidth/2}" y="${Math.min(y(0),y(row.value))}" width="${barWidth}" height="${Math.abs(y(row.value)-y(0))}"/>`).join("");
    }
    const tickRows = data.rows.length <= 5 ? data.rows.map((row,index) => ({row,index})) : [0, Math.floor((data.rows.length-1)/2),data.rows.length-1].map(index=>({row:data.rows[index],index}));
    const ticks = tickRows.map(({row,index}) => `<text x="${x(row,index)}" y="${bottom+22}" text-anchor="middle">${escapeHtml(label(row).length>20 ? label(row).slice(0,19)+"…" : label(row))}</text>`).join("");
    const tableRows = data.rows.map(row => `<tr><th scope="row"><bdi dir="auto">${escapeHtml(label(row))}</bdi></th><td><bdi dir="ltr">${row.value === null ? escapeHtml(options.missingLabel) : escapeHtml(row.token)}</bdi></td></tr>`).join("");
    return `<figure class="assistant-chart"><figcaption><strong dir="auto">${escapeHtml(data.title)}</strong><span>${escapeHtml(unit)}</span></figcaption><div class="assistant-chart-plot" role="img" tabindex="0" aria-label="${escapeHtml(data.title+" · "+unit+". "+options.chartTableHint)}"><svg viewBox="0 0 ${width} ${height}" aria-hidden="true" focusable="false" dir="ltr">${grid}${marks}${ticks}</svg></div><p class="assistant-chart-note">${escapeHtml(options.chartSummary)}</p><details class="assistant-chart-values"><summary>${escapeHtml(options.chartTableLabel)}</summary><div class="assistant-table-wrap" role="region" tabindex="0" aria-label="${escapeHtml(options.chartTableLabel)}"><table><caption class="sr-only">${escapeHtml(data.title+" · "+unit)}</caption><thead><tr><th scope="col">${escapeHtml(data.type === "line" ? options.dateLabel : options.categoryLabel)}</th><th scope="col">${escapeHtml(unit)}</th></tr></thead><tbody>${tableRows}</tbody></table></div></details></figure>`;
  }

  function blocks(lines, options, depth = 0) {
    if (depth > 8) return `<p>${escapeHtml(lines.join("\n")).replaceAll("\n", "<br>")}</p>`;
    let output = "", index = 0;
    const startsBlock = (position) => fence(lines[position]) || heading(lines[position]) || listItem(lines[position]) || /^ {0,3}>/u.test(lines[position]) || isRule(lines[position]) || tableDefinition(lines, position);
    while (index < lines.length) {
      const line = lines[index];
      if (!line.trim()) { index++; continue; }
      const codeFence = fence(line);
      if (codeFence) {
        const delimiter = codeFence[1][0], minimum = codeFence[1].length;
        const code = []; index++;
        while (index < lines.length) {
          const closing = lines[index].trim();
          if (closing.length >= minimum && [...closing].every((char) => char === delimiter)) { index++; break; }
          code.push(lines[index++]);
        }
        const language = codeFence[2].toLowerCase();
        const raw = code.join("\n");
        if (language === "chart") { output += chart(raw, options); continue; }
        const content = language === "json" ? prettyJson(raw) : raw;
        output += `<div class="assistant-code-block">${language ? `<span class="assistant-code-language">${escapeHtml(language)}</span>` : ""}<pre tabindex="0" role="region" aria-label="${escapeHtml(options.codeLabel)}" dir="ltr"><code>${escapeHtml(content)}</code></pre></div>`;
        continue;
      }
      const title = heading(line);
      if (title) {
        const level = Math.min(title[1].length + 3, 6);
        output += `<h${level}>${inline(title[2], options)}</h${level}>`; index++; continue;
      }
      const table = tableDefinition(lines, index);
      if (table) {
        const start = index;
        const rows = []; index += 2;
        let oversized = table.headers.length > 32;
        while (index < lines.length && lines[index].trim() && lines[index].includes("|") && !fence(lines[index])) {
          if (!oversized) {
            const row = tableCells(lines[index]);
            rows.push(row);
            oversized = row.length > 32 || rows.length > 500;
          }
          index++;
        }
        const width = rows.reduce((largest, row) => Math.max(largest, row.length), table.headers.length);
        if (oversized || width * rows.length > 8000) {
          output += `<p class="assistant-format-fallback">${escapeHtml(lines.slice(start, index).join("\n")).replaceAll("\n", "<br>")}</p>`;
          continue;
        }
        const cell = (value) => `<bdi dir="auto">${inline(value || "", options)}</bdi>`;
        const alignment = (column) => `assistant-align-${table.alignments[column] || "start"}`;
        output += `<div class="assistant-table-wrap" role="region" tabindex="0" aria-label="${escapeHtml(options.tableLabel)}"><table><caption class="sr-only">${escapeHtml(options.tableLabel)}</caption><thead><tr>`;
        for (let column = 0; column < width; column++) output += `<th scope="col" class="${alignment(column)}">${cell(table.headers[column] || options.columnLabel.replace("{count}", String(column + 1)))}</th>`;
        output += "</tr></thead><tbody>";
        for (const row of rows) {
          output += "<tr>";
          for (let column = 0; column < width; column++) output += `<td class="${alignment(column)}">${cell(row[column])}</td>`;
          output += "</tr>";
        }
        output += "</tbody></table></div>"; continue;
      }
      if (/^ {0,3}>/u.test(line)) {
        const quote = [];
        while (index < lines.length && /^ {0,3}>/u.test(lines[index])) quote.push(lines[index++].replace(/^ {0,3}> ?/u, ""));
        output += `<blockquote>${blocks(quote, options, depth + 1)}</blockquote>`; continue;
      }
      if (isRule(line)) { output += "<hr>"; index++; continue; }
      const item = listItem(line);
      if (item) {
        const indent = item[1].length, ordered = /^\d/u.test(item[2]), tag = ordered ? "ol" : "ul";
        output += `<${tag}${ordered ? ` start="${item[2].slice(0, -1)}"` : ""}>`;
        while (index < lines.length) {
          const current = listItem(lines[index]);
          if (!current || current[1].length !== indent || /^\d/u.test(current[2]) !== ordered) break;
          const body = [current[3]]; index++;
          while (index < lines.length) {
            if (!lines[index].trim()) {
              const following = listItem(lines[index + 1] || "");
              if (following?.[1].length === indent) { index++; break; }
              if (!lines[index + 1] || /^ */u.exec(lines[index + 1])[0].length <= indent) break;
              body.push(""); index++; continue;
            }
            if (/^ */u.exec(lines[index])[0].length <= indent) break;
            body.push(lines[index++].slice(indent + 2));
          }
          output += `<li>${blocks(body, options, depth + 1)}</li>`;
        }
        output += `</${tag}>`; continue;
      }
      const paragraph = [line]; index++;
      while (index < lines.length && lines[index].trim() && !startsBlock(index)) paragraph.push(lines[index++]);
      output += `<p>${inline(paragraph.join("\n"), options)}</p>`;
    }
    return output;
  }

  function render(value, labels = {}) {
    const options = {
      locale: labels.locale || "en",
      currencyLabel: typeof labels.currencyLabel === "function" ? labels.currencyLabel : code => code,
      chartFallback: labels.chartFallback || "The chart could not be displayed. Ask for a table instead.",
      chartTableLabel: labels.chartTableLabel || "Show chart values",
      chartTableHint: labels.chartTableHint || "Exact values are available in the table below.",
      chartSummary: labels.chartSummary || "Chart uses the values in the answer; missing values remain gaps.",
      missingLabel: labels.missingLabel || "Not available", dateLabel: labels.dateLabel || "Date", categoryLabel: labels.categoryLabel || "Category",
      units: {amount:"Amount",price:"Price",percent:"Percent",count:"Count",shares:"Shares",...(labels.units || {})},
      tableLabel: String(labels.tableLabel || "Answer table"), codeLabel: String(labels.codeLabel || "Code block"),
      columnLabel: String(labels.columnLabel || "Column {count}"),
      tones: { positive: "Positive", negative: "Negative", warning: "Warning", info: "Information", muted: "Note", ...(labels.tones || {}) },
    };
    const source = String(value ?? "").replace(/\r\n?/g, "\n");
    if (source.length > 200_000) return `<p class="assistant-format-fallback">${escapeHtml(source).replaceAll("\n", "<br>")}</p>`;
    return blocks(source.split("\n"), options);
  }

  window.PortfolioAssistantFormat = Object.freeze({ render, prettyJson, chartDefinition });
})();
