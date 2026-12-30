// Maps all 73 Olist product categories (Portuguese & English names)
// to representative category images stored under frontend/public/product-images/.
// Priority:
//   1. Verified per-SKU URL (if provided in the future)
//   2. Matching downloaded JPG photograph (URL-encoded for spaces / '&')
//   3. Matching local SVG category illustration (fallback)
//   4. /product-images/default.svg (final fallback)
// All existing SVG files are preserved. No unrelated photos are assigned.

const BASE_PATH = '/product-images'

const GROUP_LABELS = {
  electronics: 'Electronics & Tech',
  beauty: 'Health & Beauty',
  'home-furniture': 'Home & Furniture',
  appliances: 'Home Appliances',
  fashion: 'Fashion & Accessories',
  watches: 'Watches & Gifts',
  sports: 'Sports & Leisure',
  auto: 'Automotive',
  'toys-baby': 'Toys & Baby',
  gaming: 'Gaming & Consoles',
  'books-media': 'Books, Music & Media',
  'food-drinks': 'Food & Beverages',
  'tools-garden': 'Tools & Garden',
  pet: 'Pet Supplies',
  'art-party': 'Arts & Celebrations',
  business: 'Industry & Commerce',
  default: 'General Product',
}

// Exact filenames currently present in frontend/public/product-images/
const PHOTO_FILES = {
  auto: 'auto.jpg.jpg',
  bath: 'bath.jpg.jpg',
  bed: 'bed.jpg.jpg',
  computers: 'Computers & Accessories.jpg.jpg',
  fashion: 'fashion.jpg.jpg',
  furnitureDecor: 'furniture_decor.jpg.jpg',
  healthBeauty: 'health&beauty.jpg.jpg',
  housewares: 'housewares.jpg.jpg',
  shoes: 'shoes.jpg.jpg',
  sportsLeisure: 'sports_leisure.jpg.jpg',
  table: 'table.jpg.jpg',
  telephony: 'telephony.jpg.jpg',
  toys: 'toys.jpg.jpg',
  watchesGifts: 'Watches & Gifts.jpg.jpg',
}

// Use encodeURI (not encodeURIComponent) so spaces encode to %20 while '&' stays literal
// for compatibility with Vite/sirv static serving as well as Vercel CDN.
const photoUrl = (key) => (PHOTO_FILES[key] ? `${BASE_PATH}/${encodeURI(PHOTO_FILES[key])}` : null)

// Category-specific JPG photo mapping (only closely matching categories!)
const CATEGORY_TO_PHOTO = {
  auto: 'auto',
  automotivo: 'auto',

  health_beauty: 'healthBeauty',
  beleza_saude: 'healthBeauty',
  perfumery: 'healthBeauty',
  perfumaria: 'healthBeauty',
  diapers_and_hygiene: 'healthBeauty',
  fraldas_higiene: 'healthBeauty',

  computers_accessories: 'computers',
  informatica_acessorios: 'computers',
  computers: 'computers',
  pcs: 'computers',
  tablets_printing_image: 'computers',
  tablets_impressao_imagem: 'computers',

  telephony: 'telephony',
  telefonia: 'telephony',
  fixed_telephony: 'telephony',
  telefonia_fixa: 'telephony',
  electronics: 'telephony',
  eletronicos: 'telephony',
  audio: 'telephony',
  cine_photo: 'telephony',
  cine_foto: 'telephony',

  fashion_bags_accessories: 'fashion',
  fashion_bolsas_e_acessorios: 'fashion',
  fashion_male_clothing: 'fashion',
  fashion_roupa_masculina: 'fashion',
  fashio_female_clothing: 'fashion',
  fashion_female_clothing: 'fashion',
  fashion_roupa_feminina: 'fashion',
  fashion_underwear_beach: 'fashion',
  fashion_underwear_e_moda_praia: 'fashion',
  fashion_sport: 'fashion',
  fashion_esporte: 'fashion',
  fashion_childrens_clothes: 'fashion',
  fashion_roupa_infanto_juvenil: 'fashion',
  luggage_accessories: 'fashion',
  malas_acessorios: 'fashion',

  fashion_shoes: 'shoes',
  fashion_calcados: 'shoes',

  furniture_decor: 'furnitureDecor',
  moveis_decoracao: 'furnitureDecor',
  furniture_living_room: 'furnitureDecor',
  moveis_sala: 'furnitureDecor',
  office_furniture: 'furnitureDecor',
  moveis_escritorio: 'furnitureDecor',

  bed_bath_table: 'bed',
  cama_mesa_banho: 'bed',
  furniture_bedroom: 'bed',
  moveis_quarto: 'bed',
  furniture_mattress_and_upholstery: 'bed',
  moveis_colchao_e_estofado: 'bed',

  home_confort: 'bath',
  casa_conforto: 'bath',
  home_comfort_2: 'bath',
  casa_conforto_2: 'bath',

  kitchen_dining_laundry_garden_furniture: 'table',
  moveis_cozinha_area_de_servico_jantar_e_jardim: 'table',

  housewares: 'housewares',
  utilidades_domesticas: 'housewares',
  la_cuisine: 'housewares',

  sports_leisure: 'sportsLeisure',
  esporte_lazer: 'sportsLeisure',

  toys: 'toys',
  brinquedos: 'toys',
  baby: 'toys',
  bebes: 'toys',

  watches_gifts: 'watchesGifts',
  relogios_presentes: 'watchesGifts',
}

// Exact SVG illustration fallback mapping covering ALL 73 Olist categories
const CATEGORY_TO_GROUP = {
  computers_accessories: 'electronics',
  informatica_acessorios: 'electronics',
  computers: 'electronics',
  pcs: 'electronics',
  electronics: 'electronics',
  eletronicos: 'electronics',
  tablets_printing_image: 'electronics',
  tablets_impressao_imagem: 'electronics',
  telephony: 'electronics',
  telefonia: 'electronics',
  fixed_telephony: 'electronics',
  telefonia_fixa: 'electronics',
  audio: 'electronics',
  cine_photo: 'electronics',
  cine_foto: 'electronics',

  health_beauty: 'beauty',
  beleza_saude: 'beauty',
  perfumery: 'beauty',
  perfumaria: 'beauty',
  diapers_and_hygiene: 'beauty',
  fraldas_higiene: 'beauty',

  bed_bath_table: 'home-furniture',
  cama_mesa_banho: 'home-furniture',
  furniture_decor: 'home-furniture',
  moveis_decoracao: 'home-furniture',
  furniture_living_room: 'home-furniture',
  moveis_sala: 'home-furniture',
  furniture_bedroom: 'home-furniture',
  moveis_quarto: 'home-furniture',
  furniture_mattress_and_upholstery: 'home-furniture',
  moveis_colchao_e_estofado: 'home-furniture',
  office_furniture: 'home-furniture',
  moveis_escritorio: 'home-furniture',
  kitchen_dining_laundry_garden_furniture: 'home-furniture',
  moveis_cozinha_area_de_servico_jantar_e_jardim: 'home-furniture',
  home_confort: 'home-furniture',
  casa_conforto: 'home-furniture',
  home_comfort_2: 'home-furniture',
  casa_conforto_2: 'home-furniture',
  housewares: 'home-furniture',
  utilidades_domesticas: 'home-furniture',
  la_cuisine: 'home-furniture',

  home_appliances: 'appliances',
  eletrodomesticos: 'appliances',
  home_appliances_2: 'appliances',
  eletrodomesticos_2: 'appliances',
  small_appliances: 'appliances',
  eletroportateis: 'appliances',
  small_appliances_home_oven_and_coffee: 'appliances',
  portateis_casa_forno_e_cafe: 'appliances',
  air_conditioning: 'appliances',
  climatizacao: 'appliances',
  portateis_cozinha_e_preparadores_de_alimentos: 'appliances',
  small_appliances_kitchen_food_preparers: 'appliances',

  fashion_bags_accessories: 'fashion',
  fashion_bolsas_e_acessorios: 'fashion',
  fashion_shoes: 'fashion',
  fashion_calcados: 'fashion',
  fashion_male_clothing: 'fashion',
  fashion_roupa_masculina: 'fashion',
  fashio_female_clothing: 'fashion',
  fashion_female_clothing: 'fashion',
  fashion_roupa_feminina: 'fashion',
  fashion_underwear_beach: 'fashion',
  fashion_underwear_e_moda_praia: 'fashion',
  fashion_sport: 'fashion',
  fashion_esporte: 'fashion',
  fashion_childrens_clothes: 'fashion',
  fashion_roupa_infanto_juvenil: 'fashion',
  luggage_accessories: 'fashion',
  malas_acessorios: 'fashion',

  watches_gifts: 'watches',
  relogios_presentes: 'watches',

  sports_leisure: 'sports',
  esporte_lazer: 'sports',

  auto: 'auto',
  automotivo: 'auto',

  toys: 'toys-baby',
  brinquedos: 'toys-baby',
  baby: 'toys-baby',
  bebes: 'toys-baby',
  cool_stuff: 'toys-baby',

  consoles_games: 'gaming',
  pc_gamer: 'gaming',

  books_technical: 'books-media',
  livros_tecnicos: 'books-media',
  books_general_interest: 'books-media',
  livros_interesse_geral: 'books-media',
  books_imported: 'books-media',
  livros_importados: 'books-media',
  stationery: 'books-media',
  papelaria: 'books-media',
  music: 'books-media',
  musica: 'books-media',
  musical_instruments: 'books-media',
  instrumentos_musicais: 'books-media',
  cds_dvds_musicals: 'books-media',
  cds_dvds_musicais: 'books-media',
  dvds_blu_ray: 'books-media',

  food: 'food-drinks',
  alimentos: 'food-drinks',
  food_drink: 'food-drinks',
  alimentos_bebidas: 'food-drinks',
  drinks: 'food-drinks',
  bebidas: 'food-drinks',

  garden_tools: 'tools-garden',
  ferramentas_jardim: 'tools-garden',
  construction_tools_construction: 'tools-garden',
  construcao_ferramentas_construcao: 'tools-garden',
  costruction_tools_garden: 'tools-garden',
  construcao_ferramentas_jardim: 'tools-garden',
  costruction_tools_tools: 'tools-garden',
  construcao_ferramentas_ferramentas: 'tools-garden',
  construction_tools_lights: 'tools-garden',
  construcao_ferramentas_iluminacao: 'tools-garden',
  construction_tools_safety: 'tools-garden',
  construcao_ferramentas_seguranca: 'tools-garden',
  home_construction: 'tools-garden',
  casa_construcao: 'tools-garden',
  flowers: 'tools-garden',
  flores: 'tools-garden',

  pet_shop: 'pet',

  art: 'art-party',
  artes: 'art-party',
  arts_and_craftmanship: 'art-party',
  artes_e_artesanato: 'art-party',
  party_supplies: 'art-party',
  artigos_de_festas: 'art-party',
  christmas_supplies: 'art-party',
  artigos_de_natal: 'art-party',

  agro_industry_and_commerce: 'business',
  agro_industria_e_comercio: 'business',
  industry_commerce_and_business: 'business',
  industria_comercio_e_negocios: 'business',
  market_place: 'business',
  signaling_and_security: 'business',
  sinalizacao_e_seguranca: 'business',
  security_and_services: 'business',
  seguros_e_servicos: 'business',
}

export const DEFAULT_PRODUCT_IMAGE = `${BASE_PATH}/default.svg`

export function formatCategoryLabel(category) {
  if (!category || typeof category !== 'string') return 'Uncategorized'
  return category
    .replace(/_/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/\b\w/g, (ch) => ch.toUpperCase())
}

export function getProductImageInfo(category, verifiedUrl = null) {
  const normalized = typeof category === 'string' ? category.trim().toLowerCase() : ''
  const group = CATEGORY_TO_GROUP[normalized] || 'default'
  const svgFallback = `${BASE_PATH}/${group}.svg`
  const groupLabel = GROUP_LABELS[group] || GROUP_LABELS.default
  const displayLabel = normalized ? formatCategoryLabel(normalized) : groupLabel

  if (verifiedUrl && typeof verifiedUrl === 'string' && verifiedUrl.startsWith('http')) {
    return {
      src: verifiedUrl,
      fallbackSrc: svgFallback,
      group,
      label: displayLabel,
      alt: `${displayLabel} product photo`,
      isRepresentative: false,
      mediaType: 'verified',
      disclaimer: null,
    }
  }

  const photoKey = CATEGORY_TO_PHOTO[normalized]
  const jpgSrc = photoKey ? photoUrl(photoKey) : null

  if (jpgSrc) {
    return {
      src: jpgSrc,
      fallbackSrc: svgFallback,
      group,
      label: displayLabel,
      alt: `${displayLabel} representative category image`,
      isRepresentative: true,
      mediaType: 'photo',
      disclaimer: 'Representative image',
    }
  }

  return {
    src: svgFallback,
    fallbackSrc: DEFAULT_PRODUCT_IMAGE,
    group,
    label: displayLabel,
    alt: `${displayLabel} representative category illustration`,
    isRepresentative: true,
    mediaType: 'illustration',
    disclaimer: 'Representative image',
  }
}

export { CATEGORY_TO_GROUP, CATEGORY_TO_PHOTO, GROUP_LABELS, PHOTO_FILES }
