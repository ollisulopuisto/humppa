// Strict, like ruff in pyproject.toml, and listed by hand so that running it
// needs nothing but eslint itself. Left out on purpose: rules about magic
// numbers, key order and comment capitals, which argue about taste and catch
// nothing.
const errors = (...names) => Object.fromEntries(names.map((name) => [name, 'error']));

const globals = Object.fromEntries(
    ['require', 'module', 'process', 'console', 'setTimeout', 'clearTimeout', '__dirname']
        .map((name) => [name, 'readonly']));

export default [{
    files: ['device/**/*.js'],
    languageOptions: { ecmaVersion: 2020, sourceType: 'commonjs', globals },
    linterOptions: { reportUnusedDisableDirectives: 'error' },
    rules: {
        ...errors(
            // wrong, or about to be
            'array-callback-return', 'consistent-return', 'default-case-last', 'eqeqeq',
            'for-direction', 'getter-return', 'no-async-promise-executor', 'no-cond-assign',
            'no-const-assign', 'no-constant-binary-expression', 'no-constant-condition',
            'no-dupe-args', 'no-dupe-else-if', 'no-dupe-keys', 'no-duplicate-case',
            'no-empty', 'no-eval', 'no-fallthrough', 'no-func-assign', 'no-implicit-coercion',
            'no-implicit-globals', 'no-implied-eval', 'no-loop-func', 'no-new-func',
            'no-param-reassign', 'no-redeclare', 'no-return-assign', 'no-self-assign',
            'no-self-compare', 'no-shadow', 'no-sparse-arrays', 'no-template-curly-in-string',
            'no-throw-literal', 'no-undef', 'no-unreachable', 'no-unsafe-finally',
            'no-unused-expressions', 'no-useless-assignment', 'no-useless-catch',
            'no-var', 'radix', 'require-atomic-updates', 'use-isnan', 'valid-typeof',
            // harder to read than it has to be
            'no-else-return', 'no-lonely-if', 'no-nested-ternary', 'no-unneeded-ternary',
            'no-useless-concat', 'no-useless-rename', 'no-useless-return', 'object-shorthand',
            'prefer-arrow-callback', 'prefer-const', 'prefer-template'),
        'no-unused-vars': ['error', { caughtErrors: 'all' }],
        'no-use-before-define': ['error', { functions: false }],
        curly: ['error', 'multi-line'],
        complexity: ['error', 15],
        'max-depth': ['error', 3],
        'max-params': ['error', 4],
    },
}];
