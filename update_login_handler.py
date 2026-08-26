with open("frontend/src/pages/Login.tsx", "r") as f:
    code = f.read()

# Make switchRoleDemo wrapper in Login.tsx
old_btn = 'onClick={() => switchRoleDemo(item.role)}'
new_btn = '''onClick={async () => {
                    setError('');
                    try {
                      await switchRoleDemo(item.role);
                    } catch (err: any) {
                      setError(err.response?.data?.detail || 'Login failed');
                    }
                  }}'''

code = code.replace(old_btn, new_btn)

with open("frontend/src/pages/Login.tsx", "w") as f:
    f.write(code)

print("Updated Login.tsx button handler")
