/** Exclude transport or display-only fields without changing the source record. */
export function omitFields<T extends object, K extends keyof T>(
    source: T,
    ...keys: K[]
): Omit<T, K> {
    const copy = { ...source };
    for (const key of keys) delete copy[key];
    return copy;
}
