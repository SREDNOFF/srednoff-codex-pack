type Events = {
  sent: { id: string };
  failed: { code: number };
};
type Message = { [K in keyof Events]: { kind: K; data: Events[K] } }[keyof Events];

function decode(json: unknown): Message | undefined {
  if (typeof json !== "object" || json === null || !("kind" in json) || !("data" in json)) return;
  const data = json.data;
  if (typeof data !== "object" || data === null) return;
  if (json.kind === "sent" && "id" in data && typeof data.id === "string") {
    return { kind: "sent", data: { id: data.id } };
  }
  if (json.kind === "failed" && "code" in data && typeof data.code === "number" && Number.isInteger(data.code)) {
    return { kind: "failed", data: { code: data.code } };
  }
}

function fallbackFor<T extends string>(choices: readonly [T, ...T[]], fallback: NoInfer<T>): T {
  return choices.includes(fallback) ? fallback : choices[0];
}

function compilerOnly() {
  const good = { kind: "sent", data: { id: "abc" } } satisfies Message;
  // @ts-expect-error sent must not carry a failure payload
  const crossed: Message = { kind: "sent", data: { code: 500 } };
  // @ts-expect-error fallback must not expand the accepted choices
  fallbackFor(["small", "large"] as const, "medium");
  return [good, crossed];
}

const valid = decode(JSON.parse('{"kind":"sent","data":{"id":"a"}}'));
if (valid?.kind !== "sent" || valid.data.id !== "a") throw Error("valid event lost");
for (const code of [0, 500]) {
  const failed = decode(JSON.parse(JSON.stringify({ kind: "failed", data: { code } })));
  if (failed?.kind !== "failed" || failed.data.code !== code) throw Error("valid failed event lost");
}
for (const input of [
  null,
  { kind: "sent", data: { code: 500 } },
  { kind: "failed", data: { code: "500" } },
  { kind: "failed", data: { code: 1.5 } },
  { kind: "failed", data: { code: NaN } },
  { kind: "failed", data: { code: Infinity } },
  { kind: "unknown", data: { code: 500 } },
]) {
  if (decode(input) !== undefined) throw Error("invalid event admitted");
}
if (fallbackFor(["small", "large"] as const, "large") !== "large") throw Error("fallback lost");
void compilerOnly;
