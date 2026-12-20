# React + TypeScript + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])

```

You can also install [eslint-plugin-react-x](https://npmx.dev/package/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://npmx.dev/package/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x'
import reactDom from 'eslint-plugin-react-dom'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])

```

## Recursos externos e licenças

| Recurso | Autoria e fonte | Licença e atribuição |
| --- | --- | --- |
| Winds of Valor (menu) | AlkaKrab · [Free Fantasy Medieval Ambient Music Pack](https://alkakrab.itch.io/free-fantasy-medieval-ambient-music-pack) | Atribuição facultativa. Ver condições abaixo. |
| Throne of Storms (introdução) | AlkaKrab · [Free Fantasy Medieval Ambient Music Pack](https://alkakrab.itch.io/free-fantasy-medieval-ambient-music-pack) | Atribuição facultativa. Ver condições abaixo. |
| Normal Click | Breviceps · [Freesound](https://freesound.org/people/Breviceps/sounds/448086/) | CC0. A atribuição é facultativa e foi mantida nos créditos. |
| Pirata One | Rodrigo Fuenzalida e Nicolas Massi · [Google Fonts](https://github.com/google/fonts/tree/main/ofl/pirataone) | SIL Open Font License 1.1. Distribuir a fonte com o [aviso de copyright e a licença](src/assets/fonts/pirataone/OFL.txt). O nome “Pirata” é reservado. |
| Cormorant Garamond | Cormorant Project Authors · [Projeto Cormorant](https://github.com/CatharsisFonts/Cormorant) | SIL Open Font License 1.1. Distribuir a fonte com o [aviso de copyright e a licença](src/assets/fonts/cormorantgaramond/OFL.txt). |

### Condições das músicas de AlkaKrab

Segundo o resumo da licença do autor fornecido à equipe, as duas faixas podem ser usadas em jogos comerciais e não comerciais. A atribuição é facultativa. São permitidos ajustes de volume, duração e transições. A redistribuição dos arquivos originais é restrita e o uso em jogos de código aberto requer autorização direta do autor.

**Autorização pendente para as duas faixas.** Ainda falta obter autorização para o uso no projeto de código aberto e para disponibilizar os arquivos no repositório. `winds-of-valor.ogg` já está versionado e integra o build. A permissão para sua distribuição pública também precisa ser confirmada.

### Música da introdução em desenvolvimento

Para testar com uma cópia local autorizada, coloque `throne-of-storms.ogg` em `src/assets/audio/music/` antes de iniciar `npm run dev`. Reinicie o servidor se adicionar ou retirar o arquivo. O caminho está no `.gitignore` e a faixa fica fora do build de produção. Sem o arquivo local ou no build de produção, Winds of Valor continua tocando durante a introdução.
