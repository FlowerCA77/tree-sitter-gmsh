import manual_json from "../assets/manual-source.json" with { type: "json" };

import type { ManualDocument } from "./types/manual.ts";

const manual = manual_json as unknown as ManualDocument;

export default manual;
