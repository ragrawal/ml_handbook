/* The editor works on script.md offsets so untouched scenes and project notes stay intact. */
const Storyboard = (() => {
  function parse(source) {
    const scenes = [];
    let scene = null;
    let block = null;
    let offset = 0;
    let group = null;

    function endBlock() {
      if (block) block.end = offset;
      group = null;
    }

    for (const raw of source.match(/[^\n]*\n|[^\n]+$/g) || []) {
      const line = raw.replace(/\r?\n$/, "");
      const sceneHeader = line.match(/^## Scene (\d+):(.*)$/);
      const blockHeader = line.match(/^### (.*)$/);
      if (sceneHeader) {
        endBlock();
        if (scene) scene.end = offset;
        scene = {number: Number(sceneHeader[1]), title: sceneHeader[2].trim(), start: offset,
          headingEnd: offset + raw.length, blocks: []};
        scenes.push(scene);
        block = {title: "", heading: "", start: offset + raw.length, lines: []};
        scene.blocks.push(block);
      } else if (blockHeader && scene) {
        endBlock();
        block = {title: blockHeader[1].replace(/^Block \d+:\s*/, "").trim(), heading: blockHeader[1],
          headingStart: offset, start: offset + raw.length, lines: []};
        scene.blocks.push(block);
      } else if (line.startsWith("#")) {
        endBlock();
        if (scene) scene.end = offset;
        scene = null;
        block = null;
      } else if (block) {
        const tag = line.match(/^@(manim|note)\b(.*)$/);
        if (tag) {
          group = {field: tag[1] === "manim" ? "cues" : "notes", text: tag[2].trim(),
            start: offset, end: offset + raw.length};
          block.lines.push(group);
        } else if (group && line.startsWith("  ")) {
          group.text += "\n" + line.trim();
          group.end = offset + raw.length;
        } else {
          group = null;
          const previous = block.lines.at(-1);
          if (previous?.field === "spoken") {
            previous.text += "\n" + line;
            previous.end = offset + raw.length;
          } else block.lines.push({field: "spoken", text: line, start: offset, end: offset + raw.length});
        }
      }
      offset += raw.length;
    }
    endBlock();
    if (scene) scene.end = offset;
    for (const item of scenes) {
      if (item.blocks.length > 1 && item.blocks[0].lines.every((line) => !line.text.trim())) item.blocks.shift();
      for (const part of item.blocks) {
        for (const field of ["spoken", "cues", "notes"]) {
          const matches = part.lines.filter((line) => line.field === field);
          part[field] = field === "spoken"
            ? matches.map((line) => line.text).join("\n").replace(/\n{3,}/g, "\n\n").trim()
            : matches.map((line) => line.text.trim()).filter(Boolean).join("\n\n");
        }
      }
    }
    return scenes;
  }

  function replace(source, start, end, text) {
    return source.slice(0, start) + text + source.slice(end);
  }

  function removedScenes(source) {
    return [...source.matchAll(/^## Removed scene (\d+):([^\r\n]*)/gm)].map((heading) => ({
      number: Number(heading[1]), title: heading[2].trim(), start: heading.index,
    }));
  }

  function removeScene(source, scene) {
    return replace(source, scene.start, scene.start + "## Scene".length, "## Removed scene");
  }

  function restoreScene(source, scene) {
    return replace(source, scene.start, scene.start + "## Removed scene".length, "## Scene");
  }

  function proseSection(source, title) {
    const headings = [...source.matchAll(/^## (.+)\r?$/gm)];
    const index = headings.findIndex((heading) => title.test(heading[1].trim()));
    if (index === -1) return null;
    const start = headings[index].index + headings[index][0].length;
    const end = headings[index + 1]?.index ?? source.length;
    return {start, end, text: source.slice(start, end).trim()};
  }

  function outline(source) {
    return proseSection(source, /^Outline$/i)?.text || "";
  }

  function existingNotes(source) {
    return proseSection(source, /^About this video\b/i)?.text || "";
  }

  function updateOutline(source, value) {
    const section = proseSection(source, /^Outline$/i) || proseSection(source, /^About this video\b/i);
    const text = value.trim().replace(/^#{1,2}(?=\s)/gm, "###");
    if (section) return replace(source, section.start, section.end, "\n\n" + text + "\n\n");
    if (!text) return source;
    const start = source.search(/^## Scene \d+:/m);
    const index = start === -1 ? source.length : start;
    const prefix = source.slice(0, index);
    const gap = !prefix || prefix.endsWith("\n\n") ? "" : prefix.endsWith("\n") ? "\n" : "\n\n";
    return replace(source, index, index, gap + "## Outline\n\n" + text + "\n\n");
  }

  function importScenes(source, proposal) {
    const newScenes = parse(proposal);
    const existing = parse(source);
    if (!newScenes.length) throw new Error("The proposal has no numbered scenes to review.");
    const removedNumbers = new Set(removedScenes(source).map((scene) => scene.number));
    let lastNumber = 0;
    const sceneText = newScenes.map((scene) => {
      let number = Math.max(lastNumber + 1, scene.number);
      while (removedNumbers.has(number)) number++;
      if (number > 99) throw new Error("The scene proposal exceeds the renderer’s 99 scene numbers.");
      lastNumber = number;
      return proposal.slice(scene.start, scene.end).trimEnd().replace(/^## Scene \d+:/, "## Scene " + number + ":");
    }).join("\n\n");
    if (!existing.length) {
      const head = source.trimEnd();
      return (head ? head + "\n\n" : "") + sceneText + "\n";
    }
    const first = existing[0];
    for (const scene of existing.slice(1).reverse()) {
      source = replace(source, scene.start, scene.end, "");
    }
    return replace(source, first.start, first.end, sceneText + "\n\n");
  }

  function update(source, block, field, value) {
    if (field === "title") {
      if (block.headingStart === undefined) return source;
      const prefix = block.heading.match(/^Block \d+:/)?.[0];
      const heading = prefix ? prefix + " " + (value.trim() || "Untitled") : value.trim() || "Untitled";
      return replace(source, block.headingStart, block.start, "### " + heading + "\n");
    }

    const matches = block.lines.filter((line) => line.field === field && (line.text.trim() || field !== "spoken"));
    const content = entries(field, value).map((line) => {
      if (field === "spoken") return line;
      return (field === "cues" ? "@manim " : "@note ") + line.replace(/\n/g, "\n  ");
    }).join("\n\n");
    if (!matches.length) {
      if (!content) return source;
      const gap = source.slice(0, block.end).endsWith("\n\n") ? "" : source[block.end - 1] === "\n" ? "\n" : "\n\n";
      return replace(source, block.end, block.end, gap + content + "\n\n");
    }
    for (const line of matches.slice(1).reverse()) {
      source = replace(source, line.start, line.end, "");
    }
    const first = matches[0];
    const original = source.slice(first.start, first.end);
    let replacement = content;
    if (content) {
      if (field === "spoken") {
        replacement = (original.match(/^(?:[ \t]*\r?\n)+/)?.[0] || "") + replacement;
      }
      replacement += original.match(/\r?\n[\t\r\n ]*$/)?.[0] || "\n";
    }
    return replace(source, first.start, first.end, replacement);
  }

  function entries(field, value) {
    if (!value.trim()) return [];
    const text = value.trim();
    if (field === "spoken") {
      return [text.replace(/^(#+|@manim\b|@note\b)/gm, "\\$1")];
    }
    return text.split(/\n\s*\n/).map((chunk) => chunk.trim());
  }

  function renameScene(source, scene, value) {
    return replace(source, scene.start, scene.headingEnd, "## Scene " + scene.number + ": " + (value.trim() || "Untitled") + "\n");
  }

  function addScene(source, scenes) {
    const numbers = [...scenes, ...removedScenes(source)].map((scene) => scene.number);
    const number = Math.max(0, ...numbers) + 1;
    if (number > 99) throw new Error("This video already uses the highest scene number supported by the renderer.");
    const end = scenes.at(-1)?.end ?? source.length;
    const prefix = source.slice(0, end);
    const gap = !prefix || prefix.endsWith("\n\n") ? "" : prefix.endsWith("\n") ? "\n" : "\n\n";
    return {source: replace(source, end, end, gap + "## Scene " + number + ": New scene\n\n"), number};
  }

  function addBlock(source, scene) {
    const numbers = scene.blocks.map((block) => Number(block.heading.match(/^Block (\d+):/)?.[1] || 0));
    const implicit = scene.blocks.find((block) => !block.heading);
    const number = Math.max(scene.blocks.length, ...numbers) + 1;
    const end = scene.end;
    const gap = source.slice(0, end).endsWith("\n\n") ? "" : source[end - 1] === "\n" ? "\n" : "\n\n";
    const next = replace(source, end, end, gap + "### Block " + number + ": New block\n\n");
    if (!implicit) return next;
    if (!implicit.lines.some((line) => line.text.trim())) {
      return replace(next, end, end + (gap + "### Block " + number + ": New block\n\n").length,
        gap + "### Block 1: New block\n\n");
    }
    return replace(next, implicit.start, implicit.start, "\n### Block 1: Opening\n");
  }

  function moveBlock(source, first, second) {
    const left = source.slice(first.headingStart, first.end);
    const right = source.slice(second.headingStart, second.end);
    const numbered = (text, position) => {
      const number = position.heading.match(/^Block (\d+):/)?.[1];
      return number ? text.replace(/^### Block \d+:/, "### Block " + number + ":") : text;
    };
    const separator = (text) => text.endsWith("\n") ? "" : "\n\n";
    return replace(source, first.headingStart, second.end, numbered(right, first) + separator(right)
      + numbered(left, second) + separator(left));
  }

  function removeBlock(source, block) {
    return replace(source, block.headingStart, block.end, "");
  }

  return {parse, update, renameScene, addScene, addBlock, moveBlock, removeBlock, removeScene, removedScenes, restoreScene,
    outline, existingNotes, updateOutline, importScenes};
})();
