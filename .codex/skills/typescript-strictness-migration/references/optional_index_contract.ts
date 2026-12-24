type SettingsPatch = { label?: string };

function compilerOnly() {
  const valid: SettingsPatch = {};
  // @ts-expect-error explicit undefined is not part of this optional field contract
  const invalid: SettingsPatch = { label: undefined };
  const counts: Record<string, number> = {};
  // @ts-expect-error an unchecked key might be missing
  const unchecked: number = counts.missing;
  return [valid, invalid, unchecked];
}

function countOrZero(counts: Record<string, number>, key: string): number {
  return counts[key] ?? 0;
}

if (Object.hasOwn({}, "label")) throw Error("omitted field appeared");
if (!Object.hasOwn({ label: undefined }, "label")) throw Error("explicit field disappeared");
if (countOrZero({ a: 2 }, "a") !== 2) throw Error("existing count changed");
if (countOrZero({ a: 2 }, "missing") !== 0) throw Error("missing key not handled");
void compilerOnly;
