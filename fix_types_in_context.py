with open("frontend/src/context/BuilderDataContext.tsx", "r") as f:
    code = f.read()

# Fix getUserStorageKey, getStoredForUser, saveForUser
code = code.replace(
    "function getUserStorageKey(userId: string | undefined, baseKey: string): string {",
    "function getUserStorageKey(userId: string | number | undefined, baseKey: string): string {"
)
code = code.replace(
    "function getStoredForUser<T>(userId: string | undefined, baseKey: string, fallback: T): T {",
    "function getStoredForUser<T>(userId: string | number | undefined, baseKey: string, fallback: T): T {"
)
code = code.replace(
    "function saveForUser(userId: string | undefined, baseKey: string, data: any) {",
    "function saveForUser(userId: string | number | undefined, baseKey: string, data: any) {"
)

with open("frontend/src/context/BuilderDataContext.tsx", "w") as f:
    f.write(code)

print("Updated userId type signatures in BuilderDataContext.tsx")
