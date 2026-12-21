import type { NpcId } from '../../npcs'

type LocationDefinition = {
  id: string
  name: string
  npcId: NpcId
  path: string
  markerX: number
  markerY: number
  labelX: number
  labelY: number
}

// Paths, markers and labels use the original 1344 × 756 illustration coordinates.
export const locations = [
  {
    id: 'inn',
    markerX: 161,
    markerY: 88,
    name: 'Estalagem',
    npcId: 'bruno',
    labelX: 171,
    labelY: 220,
    path: `M76 121 L78 70 Q82 57 125 51 Q155 39 187 57
      Q235 75 261 110 L253 112 L253 137 Q267 140 264 161
      Q250 179 229 163 L228 145 L213 154 L167 141 L124 152 Z
      M76 171 Q77 151 96 155 L106 157 L115 147 L127 161
      L114 165 L111 186 L102 185 L99 173 L90 173 L89 184 L81 182 L82 169 Z`,
  },
  {
    id: 'barracks',
    markerX: 1180,
    markerY: 102,
    name: 'Quartel',
    npcId: 'aldric',
    labelX: 1170,
    labelY: 298,
    path: `M1053 160 L1111 136 L1111 111 L1106 109 L1133 55
      Q1125 44 1133 29 Q1142 44 1166 48 L1248 80 Q1260 83 1270 74
      L1267 85 L1257 94 L1282 135 L1278 141 L1278 222 L1261 228
      L1165 260 L1126 237 L1116 268 L1111 264 L1108 237 L1120 201
      L1161 218 L1194 205 L1142 184 L1142 167 L1120 174 L1092 183
      L1094 215 L1056 227 Z`,
  },
  {
    id: 'square',
    markerX: 692,
    markerY: 347,
    name: 'Praça',
    npcId: 'silas',
    labelX: 732,
    labelY: 412,
    path: `M645 327 L655 326 L655 318 L665 316 L665 310 L653 311
      L672 283 L713 284 L730 314 L718 314 L718 331 Q727 335 723 352
      L740 354 L753 346 L754 323 L820 337 L815 361 L817 374
      L805 377 L801 386 L742 373 L715 370 Q683 378 662 364
      L661 338 L666 332 L666 322 L660 322 L660 331 L645 332 Z`,
  },
  {
    id: 'potionShop',
    markerX: 149,
    markerY: 476,
    name: 'Loja de poções',
    npcId: 'lanser',
    labelX: 181,
    labelY: 656,
    path: `M88 498 Q119 457 120 422 L125 419 L130 429 L162 441
      Q176 408 181 355 L183 334 L186 358 Q195 435 221 454
      L213 458 L226 461 L233 445 L239 465 Q249 487 268 504
      L259 506 L283 514 L280 540 L262 537 L261 514 L258 513
      L259 548 L269 550 L269 561 L253 565 L258 572 L236 580
      L225 572 L197 583 L197 598 L141 624 L103 605 L101 557
      L94 556 L100 542 L96 503 Z`,
  },
  {
    id: 'market',
    markerX: 1150,
    markerY: 541,
    name: 'Mercado',
    npcId: 'lyra',
    labelX: 1176,
    labelY: 425,
    path: `M1060 554 L1103 526 L1113 530 L1115 510 Q1154 490 1187 460
      L1191 471 L1220 517 L1219 523 L1248 526 Q1254 545 1268 559
      L1261 561 L1261 588 Q1273 589 1270 610 L1261 615
      Q1257 628 1241 622 L1233 616 L1231 626 L1244 626 L1254 649
      L1254 666 L1223 668 L1218 629 L1206 633 L1206 641 L1192 652
      L1148 640 L1147 633 L1137 636 L1099 624 L1098 611
      L1088 615 L1063 608 Z`,
  },
] as const satisfies readonly LocationDefinition[]

export type VillageLocation = (typeof locations)[number]
export type LocationId = VillageLocation['id']
