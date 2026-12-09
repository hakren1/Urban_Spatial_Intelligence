// ============================================================================
// URBAN SPATIAL INTELLIGENCE: LAND-COVER TRANSITION (2015 - 2025)
// Study Area: Campinas, SP (EPSG:31983 - SIRGAS 2000 / UTM Zone 23S)
// ============================================================================

var campinas = ee.FeatureCollection('projects/aaaaa-457717/assets/campinas_limite_31983');
var aoi = campinas.geometry();
Map.centerObject(campinas, 11);

// 1. PRÉ-PROCESSAMENTO LANDSAT 8/9 C2 L2 (ÓPTICO + ÍNDICES + TERMAL LST)
function prepLandsat(image) {
  var qa = image.select('QA_PIXEL');
  var mask = qa.bitwiseAnd(1 << 3).eq(0)
               .and(qa.bitwiseAnd(1 << 4).eq(0));
  
  var optical = image.select(['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7'])
                     .multiply(0.0000275).add(-0.2)
                     .rename(['BLUE', 'GREEN', 'RED', 'NIR', 'SWIR1', 'SWIR2']);
  
  var lst = image.select('ST_B10')
                 .multiply(0.00341802).add(149.0).subtract(273.15)
                 .rename('LST');
  
  var ndvi = optical.normalizedDifference(['NIR', 'RED']).rename('NDVI');
  var ndbi = optical.normalizedDifference(['SWIR1', 'NIR']).rename('NDBI');
  var mndwi = optical.normalizedDifference(['GREEN', 'SWIR1']).rename('MNDWI');
  var bsi = optical.expression(
    '((SWIR1 + RED) - (NIR + BLUE)) / ((SWIR1 + RED) + (NIR + BLUE))',
    {'SWIR1': optical.select('SWIR1'), 'RED': optical.select('RED'),
     'NIR': optical.select('NIR'), 'BLUE': optical.select('BLUE')}
  ).rename('BSI'); // Bare Soil Index (separa solo exposto de urbano)
  
  return optical.addBands([lst, ndvi, ndbi, mndwi, bsi])
                .updateMask(mask)
                .clip(aoi);
}

// 2. MOSAICOS DA ESTAÇÃO SECA (ABRIL A OUTUBRO)
var col2015 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .filterBounds(aoi)
  .filterDate('2015-04-01', '2015-10-31')
  .filter(ee.Filter.lt('CLOUD_COVER', 20))
  .map(prepLandsat)
  .median();

var col2025 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2'))
  .filterBounds(aoi)
  .filterDate('2025-04-01', '2025-10-31')
  .filter(ee.Filter.lt('CLOUD_COVER', 20))
  .map(prepLandsat)
  .median();

// 3. REFERÊNCIA OFICIAL MAPBIOMAS BRASIL (30m) PARA TREINO PURO
var mapbiomas = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection9/mapbiomas_collection90_integration_v1')
  .select('classification_2023')
  .clip(aoi);

// Remapeia MapBiomas -> 1: Urbano (24) | 2: Floresta (3,4,5,6,49) | 3: Agro/Pastagem/Solo (14,15,18,19,20,21,25,39,41) | 4: Água (26,33)
var refClasses = mapbiomas.remap(
  [24,  3, 4, 5, 6, 49,  14, 15, 18, 19, 20, 21, 25, 39, 41,  26, 33],
  [ 1,  2, 2, 2, 2,  2,   3,  3,  3,  3,  3,  3,  3,  3,  3,   4,  4]
).rename('class');

// Filtra apenas pixels homogêneos (vizinhança 3x3 da mesma classe) para eliminar bordas mistas
var homogeneous = refClasses.focalMode(1, 'square').eq(refClasses);
var pureRef = refClasses.updateMask(homogeneous);

var bands = ['BLUE', 'GREEN', 'RED', 'NIR', 'SWIR1', 'SWIR2', 'LST', 'NDVI', 'NDBI', 'MNDWI', 'BSI'];

var samples = col2025.select(bands).addBands(pureRef).stratifiedSample({
  numPoints: 2500,
  classBand: 'class',
  region: aoi,
  scale: 30,
  seed: 42,
  geometries: false
}).randomColumn('random', 42);

var trainSet = samples.filter(ee.Filter.lt('random', 0.7));
var valSet = samples.filter(ee.Filter.gte('random', 0.7));

var classifier = ee.Classifier.smileRandomForest(150).train({
  features: trainSet,
  classProperty: 'class',
  inputProperties: bands
});

var validated = valSet.classify(classifier);
var confMatrix = validated.errorMatrix('class', 'classification');
print('Acurácia Global (%):', confMatrix.accuracy().multiply(100));
print('Índice Kappa:', confMatrix.kappa());

// 4. CLASSIFICAÇÃO 2025 (RANDOM FOREST - 89.05% ACURÁCIA) E BASE HISTÓRICA 2015
var mb2015 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection9/mapbiomas_collection90_integration_v1')
  .select('classification_2015')
  .clip(aoi);

var class2015 = mb2015.remap(
  [24,  3, 4, 5, 6, 49,  14, 15, 18, 19, 20, 21, 25, 39, 41,  26, 33],
  [ 1,  2, 2, 2, 2,  2,   3,  3,  3,  3,  3,  3,  3,  3,  3,   4,  4]
).focalMode(1, 'square').toByte().rename('LC_2015');

var rf2025 = col2025.select(bands).classify(classifier).focalMode(1, 'square').toByte();

// Consistência urbana: mantém a mancha consolidada de 2015 e adiciona as novas áreas detectadas pelo RF em 2025
var class2025 = rf2025.where(class2015.eq(1), 1).toByte().rename('LC_2025');

var urbanExpansion = class2015.neq(1).and(class2025.eq(1)).selfMask().rename('Urban_Expansion');

var palette = ['#ef4444', '#15803d', '#eab308', '#2563eb'];
Map.addLayer(class2015, {min: 1, max: 4, palette: palette}, 'Uso do Solo 2015', false);
Map.addLayer(class2025, {min: 1, max: 4, palette: palette}, 'Uso do Solo 2025');
Map.addLayer(urbanExpansion, {palette: ['#f97316']}, 'Expansão Urbana (2015-2025)');

// 5. ÁREAS POR CLASSE (ha)
function calcAreaHa(img, label) {
  var areaImg = ee.Image.pixelArea().divide(10000).addBands(img);
  var stats = areaImg.reduceRegion({
    reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'class'}),
    geometry: aoi,
    scale: 30,
    maxPixels: 1e10
  });
  print('Área por Classe (ha) - ' + label + ':', stats);
}

calcAreaHa(class2015, '2015');
calcAreaHa(class2025, '2025');

// 6. EXPORTAÇÃO PARA O QGIS (EPSG:31983)
Export.image.toDrive({
  image: class2015,
  description: 'Campinas_LandCover_2015_UTM23S',
  folder: 'GEE_Campinas_Urban',
  region: aoi,
  scale: 30,
  crs: 'EPSG:31983',
  maxPixels: 1e10
});

Export.image.toDrive({
  image: class2025,
  description: 'Campinas_LandCover_2025_UTM23S',
  folder: 'GEE_Campinas_Urban',
  region: aoi,
  scale: 30,
  crs: 'EPSG:31983',
  maxPixels: 1e10
});