# 1. Update tsconfig.app.json
with open("frontend/tsconfig.app.json", "r") as f:
    ts = f.read()

ts = ts.replace('"verbatimModuleSyntax": true', '"verbatimModuleSyntax": false')
with open("frontend/tsconfig.app.json", "w") as f:
    f.write(ts)

# 2. Update types/index.ts to ensure address is in Vendor
with open("frontend/src/types/index.ts", "r") as f:
    types_content = f.read()

if "address?:" not in types_content:
    types_content = types_content.replace('email?: string;', 'email?: string;\n  address?: string;')
    with open("frontend/src/types/index.ts", "w") as f:
        f.write(types_content)

print("TypeScript configuration and Vendor interface updated.")
