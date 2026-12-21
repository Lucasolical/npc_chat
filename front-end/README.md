# Before the Ashes — Front-end

Em Grimália, um viajante descobre que um dragão atacará a vila ao pôr do sol. Restam poucas horas para conhecer os habitantes, buscar ajuda e decidir quais lugares visitar.

Este é um projeto acadêmico da disciplina de TELP do curso de Sistemas de Informação da Universidade do Estado da Bahia (UNEB). O front-end usa React, TypeScript, Vite, CSS e ESLint.

## Como executar

Use Node.js e npm. As versões instaladas do Vite e do ESLint são compatíveis em conjunto com Node.js `^20.19.0 || ^22.13.0 || >=24`. O projeto foi testado com Node.js 22.24.0 e npm 10.9.9.

Primeiro, siga a [configuração do Python e do arquivo .env](../README.md#como-executar-o-jogo).
Na raiz do projeto, com o ambiente virtual ativo, inicie a API em um terminal.

```sh
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Em outro terminal, no diretório `front-end/`, instale as dependências do `package-lock.json` e inicie o servidor de desenvolvimento.

```sh
npm ci
npm run dev
```

Abra o endereço exibido pelo Vite no terminal. O menu funciona sem a API. Para começar uma partida, mantenha os dois servidores ativos.
O proxy do Vite encaminha `/api` para `http://127.0.0.1:8000`. Nunca coloque a chave da IA em variáveis `VITE_` ou em arquivos do front-end.

| Comando | Finalidade |
| --- | --- |
| `npm run lint` | Verificar o código com ESLint. |
| `npm run build` | Verificar a tipagem com TypeScript e gerar a versão de produção em `dist/`. |
| `npm run preview` | Servir localmente a versão gerada pelo build. |

## Estrutura do front-end

| Caminho | Responsabilidade |
| --- | --- |
| `src/main.tsx` e `src/App.tsx` | Iniciar o React e carregar os estilos globais. O App coordena as telas, as preferências e o áudio. |
| `src/screens/` | Reunir os componentes e estilos de cada tela. `menu/Menu.tsx` controla a seleção e o foco no menu principal. Os contornos e as posições dos nomes no mapa ficam em `village/locations.ts`. |
| `src/components/` | Compartilhar o logotipo, o símbolo da brasa e a estrutura de Opções e Créditos. |
| `src/assets/` | Armazenar imagens, fontes, licenças das fontes e arquivos de áudio. |
| `src/hooks/` | Controlar o áudio e coordenar a sessão do jogo em `useGame.ts`. |
| `src/services/gameApi.ts` | Tipar o estado, fazer requisições e ler os eventos NDJSON do diálogo. |
| `src/settings.ts` | Definir, validar, carregar e salvar as configurações. |
| `src/npcs.ts` | Centralizar os nomes, papéis e cenários dos personagens e definir o tipo `NpcId`. |
| `src/index.css` | Registrar as fontes e definir as cores, famílias tipográficas e regras globais. |
| `vite.config.ts` | Configurar o React no Vite e detectar a música opcional da introdução. |

## Funcionalidades implementadas

- **Menu principal** — navegação com mouse, setas para cima e para baixo ou Tab. Enter e Espaço ativam o botão em foco.
- **Opções** — controle dos volumes, tela cheia, velocidade do texto e restauração dos valores padrão.
- **Introdução** — Jogar abre seis momentos narrativos. O avanço é automático ou manual por clique, toque, Enter ou Espaço. Com movimento reduzido, cada momento aparece sem animação e aguarda o jogador. Ao final, Começar abre o mapa de Grimália.
- **Grimália** — selecione um local com clique ou toque. Pelo teclado, use Tab ou Shift + Tab para explorar e Enter ou Espaço para selecionar. A API autoriza a entrada. As brasas indicam as visitas restantes e os locais já visitados ficam bloqueados.
- **Encontros** — envie de 1 a 600 caracteres por Enter ou Enviar. A fala mais recente aparece em trechos na parte inferior da cena. Histórico exibe a conversa completa da visita, inclusive durante a resposta. Esc fecha o histórico. Aguarde a conclusão para enviar outra mensagem ou sair. Voltar à vila e Esc pedem confirmação. Encerrar a visita avança o tempo e impede o retorno ao local.
- **Diário de viagem** — consulte período e horário, brasas de visitas restantes, moedas, inventário e relações no mapa e nos encontros. O diário destaca o personagem da visita e mostra a confiança sem escala fixa. Os losangos e a fração de irritação usam os valores e o limite enviados pela API. Abrir o diário apenas exibe o estado recebido, inclusive após cada conversa. Feche com Esc ou Fechar. Se a sincronização falhar, use Sincronizar antes de continuar. Nenhuma mensagem é reenviada automaticamente.
- **Desfecho** — ao encerrar a terceira visita, a tela apresenta “A noite chegou.”, a narrativa da partida, o título oficial e o resultado. Use Voltar ao menu ou Esc após a conclusão.
- **Créditos e despedida** — a tela de créditos identifica a equipe e os recursos sonoros. Sair do jogo interrompe a música e tenta fechar a aba. Se o navegador impedir o fechamento, aparece a despedida.

Em Opções, nos Créditos, na introdução e na vila, Esc retorna ao menu e restaura o foco. Em tela cheia, o primeiro Esc sai desse modo. Voltar ao menu descarta a partida. Recarregar a página perde o progresso. As preferências locais são preservadas.

## Ilustrações de Grimália

O prólogo pré-carrega as três artes JPEG de 1344 × 756 em `src/assets/village/`.
O mapa usa o campo `period` recebido da API, conforme `src/screens/village/villageImages.ts`.

| Período da API | Apresentação |
| --- | --- |
| `manha` | `village_morning.jpg` |
| `meio_dia` | `village_midday.jpg` |
| `tarde` | `village_afternoon.jpg` |
| `noite` | Tela de desfecho |

Quando o servidor confirma o encerramento da visita e retorna um novo período diurno, a arte anterior permanece visível até a próxima carregar. A nova imagem aparece gradualmente em 1,5 segundo com `ease-in-out`. Com movimento reduzido, a troca é imediata. Cancelar a saída mantém a visita e o período atuais.

## Apresentação dos finais

A tela `screens/nightfall/Nightfall.tsx` atende aos cinco finais. O título e
a indicação de Vitória ou Derrota vêm diretamente de `ending` na resposta do
servidor. O React não interpreta o texto da IA nem calcula o resultado pelo inventário.

O hook `useGame` solicita a narrativa em `POST /api/games/{gameId}/ending`.
O leitor NDJSON em `services/gameApi.ts` atualiza os parágrafos conforme chegam.
A velocidade de texto ajusta a abertura e as revelações visuais sem retardar a
transmissão. Com movimento reduzido, as pausas e animações são dispensadas.
A região de leitura tem rolagem para textos extensos e a música da vila continua.

O servidor guarda a narrativa final, inclusive quando substitui uma resposta
incompleta pela descrição oficial. Se a transmissão falhar, o navegador consulta
a sessão sem pedir outra geração. Se a recuperação falhar ou o limite de 35 segundos
for atingido, exibe a descrição oficial recebida no encerramento da visita.

## Personagens de Grimália

Em `src/screens/village/locations.ts`, cada local mantém seu próprio `id` e referencia um personagem por `npcId`. Esse identificador é a chave em `src/npcs.ts` e corresponde ao identificador em `rpg/npcs.py` da branch `develop`. O mapa exibe apenas o nome do local.

| locationId | Local | npcId | Nome | Papel |
| --- | --- | --- | --- | --- |
| `inn` | Estalagem | `bruno` | Bruno | Estalajadeiro |
| `square` | Praça | `silas` | Silas | Bardo |
| `barracks` | Quartel | `aldric` | Aldric | Guarda do portão |
| `market` | Mercado | `lyra` | Lyra | Mercadora |
| `potionShop` | Loja de poções | `lanser` | Lanser | Mago |

Os cinco encontros usam a mesma apresentação em `src/screens/encounter/EncounterScene.tsx`. A propriedade obrigatória `scene` em `src/npcs.ts` aponta para a ilustração de cada personagem em `src/assets/npcs/<npcId>.jpg` (1344 × 756, 16:9). O CSS preserva a proporção da arte e concentra o gradiente escuro junto ao diálogo. O histórico e a fala atual usam as mesmas mensagens mantidas por `Encounter.tsx`.

## Áudio e preferências

O navegador pode exigir uma interação para iniciar a música. Winds of Valor acompanha o menu, as opções e os créditos. Quando a faixa local está disponível, a introdução começa com Throne of Storms desde o início. As trocas de música usam 600 ms de redução gradual do volume e 900 ms de entrada da nova faixa. Avançar na narrativa e entrar em Grimália mantém a mesma música em reprodução.

As preferências ficam no `localStorage` do navegador, na chave `npc-chat.options`. Os padrões são 80% de volume geral, 60% de música, 80% de efeitos e velocidade Normal. As outras velocidades são Lenta e Rápida. Ao carregar, cada valor inválido ou ausente recebe o padrão correspondente.

O volume geral multiplica o volume de cada categoria. Somente o clique recebe um fator adicional de `0.65`.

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

Para testar com uma cópia local autorizada, coloque `throne-of-storms.ogg` em `src/assets/audio/music/` antes de iniciar `npm run dev`. Reinicie o servidor se adicionar ou retirar o arquivo. O caminho está no `.gitignore` e a faixa fica fora do build de produção. Sem o arquivo local ou no build de produção, Winds of Valor continua tocando durante a introdução e na vila.

## Créditos

- **Desenvolvimento** — Felipe de Jesus Mendonça, Letícia da Mata Neri Santa Isabel, Lucas Oliveira Caldas e Sofia Macêdo Costa.
- **Arte visual** — Letícia da Mata Neri Santa Isabel.
- **Agradecimento especial** — José Grimaldo da Silva Filho.
