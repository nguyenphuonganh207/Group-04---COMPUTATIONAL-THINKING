import { request } from "./client";

export function parseReceipts(files) {
  const body = new FormData();
  files.forEach((file) => body.append("files", file));
  return request("/receipts/parse", { method: "POST", body });
}