// dstack guardrails for the browser bundle.
// Merge into eslint.config.js:
//   import dstack from './eslint.dstack.js'
//   export default [ ...yourExistingConfig, ...dstack ]
// Adjust the package list to what this project could misuse.

const serverOnly = 'is server-only. Call a function in api/ instead of importing it in browser code.'

export default [
  {
    files: ['src/**/*.{ts,tsx,js,jsx}'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          paths: [
            { name: 'openai', message: `openai ${serverOnly}` },
            { name: '@anthropic-ai/sdk', message: `@anthropic-ai/sdk ${serverOnly}` },
            { name: '@google/genai', message: `@google/genai ${serverOnly}` },
            { name: '@ai-sdk/openai', message: `@ai-sdk/openai ${serverOnly}` },
            { name: '@ai-sdk/anthropic', message: `@ai-sdk/anthropic ${serverOnly}` },
            { name: '@ai-sdk/google', message: `@ai-sdk/google ${serverOnly}` },
            { name: 'resend', message: `resend ${serverOnly}` },
            { name: 'postgres', message: `postgres ${serverOnly}` },
          ],
          patterns: [
            {
              group: ['**/api/**', '../api/*', '../../api/*'],
              message: 'Browser code must not import from api/. Call the endpoint over HTTP.',
            },
          ],
        },
      ],
      'no-restricted-syntax': [
        'error',
        {
          selector:
            "MemberExpression[object.type='MemberExpression'][object.object.type='MetaProperty'][object.property.name='env'][property.name=/SERVICE_ROLE|SECRET|PRIVATE|HASH_KEY|HASH_IV|PASSWORD/]",
          message:
            'This env var looks like a secret. Secrets must never be read in browser code (VITE_* vars are public). Read it in an api/ function.',
        },
      ],
    },
  },
]
