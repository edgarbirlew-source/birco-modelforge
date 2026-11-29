"""Writes host/public/landscape/data/species.json and regions.json: the plant palette the landscape generator draws from.

Sizes are typical mature height and spread in metres from published extension and nursery fact sheets (UGA Extension,
NC State Extension Plant Toolbox, USDA PLANTS, USFS Silvics). They are ranges for an average landscape-grown plant,
not a measurement of one plant: size_basis says so on every entry. Zones are USDA hardiness zones.
The `standin` field names an existing ModelForge kit piece used ONLY to stand in for layout until the vegetation lanes
deliver the real species model; the library screen labels those 'Stand-in', never 'Finished'.
    python recon/landscape/make_species.py
"""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FT = .3048
BASIS = 'typical mature range from extension / USDA fact sheets (not one measured plant)'

# id, name, botanical, group, height ft (lo, hi), spread ft (lo, hi), zones, form, regions, water, extras
S = [
 # deciduous trees
 ('red_maple', 'Red maple', 'Acer rubrum', 'deciduous_tree', (40, 60), (30, 40), (3, 9), 'upright', 'ga_piedmont ga_mountains ga_coastal northeast midwest', 'medium', dict(autumn='red')),
 ('sugar_maple', 'Sugar maple', 'Acer saccharum', 'deciduous_tree', (60, 75), (40, 50), (3, 8), 'upright', 'ga_mountains northeast midwest', 'medium', dict(autumn='orange')),
 ('silver_maple', 'Silver maple', 'Acer saccharinum', 'deciduous_tree', (50, 70), (35, 50), (3, 9), 'spreading', 'ga_piedmont northeast midwest', 'wet', {}),
 ('japanese_maple', 'Japanese maple', 'Acer palmatum', 'flowering_tree', (15, 25), (15, 25), (5, 8), 'small_round', 'ga_piedmont ga_mountains northeast pacific_nw', 'medium', dict(autumn='red')),
 ('white_oak', 'White oak', 'Quercus alba', 'deciduous_tree', (50, 80), (50, 80), (3, 9), 'broad', 'ga_piedmont ga_mountains northeast midwest', 'medium', dict(autumn='russet')),
 ('red_oak', 'Northern red oak', 'Quercus rubra', 'deciduous_tree', (60, 75), (45, 50), (3, 8), 'broad', 'ga_mountains ga_piedmont northeast midwest', 'medium', dict(autumn='red')),
 ('live_oak', 'Southern live oak', 'Quercus virginiana', 'deciduous_tree', (40, 80), (60, 100), (8, 11), 'broad', 'ga_coastal florida', 'medium', dict(evergreen=True)),
 ('water_oak', 'Water oak', 'Quercus nigra', 'deciduous_tree', (50, 80), (40, 60), (6, 9), 'broad', 'ga_piedmont ga_coastal', 'wet', {}),
 ('willow_oak', 'Willow oak', 'Quercus phellos', 'deciduous_tree', (40, 75), (30, 50), (5, 9), 'upright', 'ga_piedmont ga_coastal', 'medium', {}),
 ('southern_red_oak', 'Southern red oak', 'Quercus falcata', 'deciduous_tree', (60, 80), (40, 50), (6, 9), 'broad', 'ga_piedmont ga_coastal', 'dry', {}),
 ('river_birch', 'River birch', 'Betula nigra', 'deciduous_tree', (40, 70), (40, 60), (4, 9), 'slender', 'ga_piedmont ga_mountains northeast', 'wet', {}),
 ('sycamore', 'American sycamore', 'Platanus occidentalis', 'deciduous_tree', (75, 100), (75, 100), (4, 9), 'spreading', 'ga_piedmont ga_mountains northeast midwest', 'wet', {}),
 ('sweetgum', 'Sweetgum', 'Liquidambar styraciflua', 'deciduous_tree', (60, 75), (40, 50), (5, 9), 'upright', 'ga_piedmont ga_coastal', 'medium', dict(autumn='purple')),
 ('tulip_poplar', 'Tulip poplar', 'Liriodendron tulipifera', 'deciduous_tree', (70, 90), (35, 50), (4, 9), 'upright', 'ga_piedmont ga_mountains northeast', 'medium', dict(autumn='yellow')),
 ('pecan', 'Pecan', 'Carya illinoinensis', 'fruit_tree', (70, 100), (40, 75), (5, 9), 'broad', 'ga_coastal ga_piedmont', 'medium', {}),
 ('hickory', 'Shagbark hickory', 'Carya ovata', 'deciduous_tree', (60, 80), (25, 40), (4, 8), 'upright', 'ga_piedmont ga_mountains midwest', 'medium', {}),
 ('black_gum', 'Black gum', 'Nyssa sylvatica', 'deciduous_tree', (30, 50), (20, 30), (4, 9), 'upright', 'ga_piedmont ga_mountains ga_coastal', 'wet', dict(autumn='red')),
 ('bald_cypress', 'Bald cypress', 'Taxodium distichum', 'conifer', (50, 70), (20, 30), (4, 10), 'pyramid', 'ga_coastal florida', 'wet', {}),
 ('weeping_willow', 'Weeping willow', 'Salix babylonica', 'deciduous_tree', (30, 40), (30, 40), (6, 8), 'spreading', 'ga_piedmont northeast', 'wet', {}),
 ('cottonwood', 'Eastern cottonwood', 'Populus deltoides', 'deciduous_tree', (75, 100), (50, 75), (2, 9), 'spreading', 'midwest prairie', 'wet', {}),
 ('aspen', 'Quaking aspen', 'Populus tremuloides', 'deciduous_tree', (40, 50), (20, 30), (1, 7), 'slender', 'mountain_west', 'medium', dict(autumn='yellow')),
 ('american_elm', 'American elm', 'Ulmus americana', 'deciduous_tree', (60, 80), (40, 60), (3, 9), 'spreading', 'northeast midwest', 'medium', {}),
 ('ginkgo', 'Ginkgo', 'Ginkgo biloba', 'deciduous_tree', (50, 80), (30, 40), (3, 8), 'upright', 'ga_piedmont northeast', 'medium', dict(autumn='yellow')),
 # conifers and evergreens
 ('loblolly_pine', 'Loblolly pine', 'Pinus taeda', 'conifer', (60, 90), (25, 35), (6, 9), 'pine', 'ga_piedmont ga_coastal', 'medium', {}),
 ('longleaf_pine', 'Longleaf pine', 'Pinus palustris', 'conifer', (80, 100), (30, 40), (7, 10), 'pine', 'ga_coastal florida', 'dry', {}),
 ('shortleaf_pine', 'Shortleaf pine', 'Pinus echinata', 'conifer', (80, 100), (20, 35), (6, 9), 'pine', 'ga_piedmont ga_mountains', 'dry', {}),
 ('slash_pine', 'Slash pine', 'Pinus elliottii', 'conifer', (60, 100), (30, 50), (7, 10), 'pine', 'ga_coastal florida', 'wet', {}),
 ('white_pine', 'Eastern white pine', 'Pinus strobus', 'conifer', (50, 80), (20, 40), (3, 8), 'pine', 'ga_mountains northeast', 'medium', {}),
 ('virginia_pine', 'Virginia pine', 'Pinus virginiana', 'conifer', (15, 40), (10, 30), (5, 8), 'pine', 'ga_piedmont ga_mountains', 'dry', {}),
 ('ponderosa_pine', 'Ponderosa pine', 'Pinus ponderosa', 'conifer', (60, 100), (25, 30), (3, 7), 'pine', 'mountain_west desert_sw', 'dry', {}),
 ('blue_spruce', 'Colorado blue spruce', 'Picea pungens', 'conifer', (30, 60), (10, 20), (2, 7), 'pyramid', 'mountain_west northeast', 'medium', {}),
 ('norway_spruce', 'Norway spruce', 'Picea abies', 'conifer', (40, 60), (25, 30), (2, 7), 'pyramid', 'northeast midwest', 'medium', {}),
 ('douglas_fir', 'Douglas fir', 'Pseudotsuga menziesii', 'conifer', (40, 80), (12, 20), (4, 6), 'pyramid', 'pacific_nw mountain_west', 'medium', {}),
 ('fraser_fir', 'Fraser fir', 'Abies fraseri', 'conifer', (30, 50), (15, 25), (4, 7), 'pyramid', 'ga_mountains', 'medium', {}),
 ('eastern_hemlock', 'Eastern hemlock', 'Tsuga canadensis', 'conifer', (40, 70), (25, 35), (3, 7), 'pyramid', 'ga_mountains northeast', 'wet', {}),
 ('eastern_red_cedar', 'Eastern red cedar', 'Juniperus virginiana', 'conifer', (30, 65), (8, 25), (2, 9), 'pyramid', 'ga_piedmont ga_coastal midwest prairie', 'dry', {}),
 ('leyland_cypress', 'Leyland cypress', 'x Cuprocyparis leylandii', 'conifer', (60, 70), (15, 25), (6, 10), 'pyramid', 'ga_piedmont ga_coastal', 'medium', dict(screen=True)),
 ('italian_cypress', 'Italian cypress', 'Cupressus sempervirens', 'conifer', (40, 60), (5, 10), (7, 10), 'column', 'mediterranean desert_sw', 'dry', {}),
 ('arborvitae_green_giant', "Arborvitae 'Green Giant'", 'Thuja standishii x plicata', 'conifer', (40, 60), (12, 20), (5, 8), 'column', 'ga_piedmont northeast', 'medium', dict(screen=True)),
 ('southern_magnolia', 'Southern magnolia', 'Magnolia grandiflora', 'flowering_tree', (60, 80), (30, 40), (6, 10), 'pyramid_broad', 'ga_piedmont ga_coastal florida', 'medium', dict(evergreen=True, bloom='late spring', flower='white')),
 ('american_holly', 'American holly', 'Ilex opaca', 'flowering_tree', (15, 30), (10, 20), (5, 9), 'pyramid_broad', 'ga_piedmont ga_coastal ga_mountains', 'medium', dict(evergreen=True)),
 ('redwood', 'Coast redwood', 'Sequoia sempervirens', 'conifer', (200, 300), (30, 50), (7, 9), 'pyramid', 'pacific_nw', 'wet', {}),
 # flowering and ornamental trees
 ('flowering_dogwood', 'Flowering dogwood', 'Cornus florida', 'flowering_tree', (15, 30), (15, 30), (5, 9), 'small_round', 'ga_piedmont ga_mountains ga_coastal northeast', 'medium', dict(bloom='spring', flower='white', autumn='red')),
 ('eastern_redbud', 'Eastern redbud', 'Cercis canadensis', 'flowering_tree', (20, 30), (25, 35), (4, 9), 'small_round', 'ga_piedmont ga_mountains midwest', 'medium', dict(bloom='early spring', flower='magenta')),
 ('crape_myrtle', 'Crape myrtle', 'Lagerstroemia indica', 'flowering_tree', (15, 25), (15, 25), (7, 9), 'vase', 'ga_piedmont ga_coastal florida desert_sw', 'dry', dict(bloom='summer', flower='pink')),
 ('yoshino_cherry', 'Yoshino cherry', 'Prunus x yedoensis', 'flowering_tree', (40, 50), (40, 50), (5, 8), 'small_round', 'ga_piedmont northeast pacific_nw', 'medium', dict(bloom='early spring', flower='pale pink')),
 ('saucer_magnolia', 'Saucer magnolia', 'Magnolia x soulangeana', 'flowering_tree', (20, 30), (20, 30), (4, 9), 'small_round', 'ga_piedmont northeast', 'medium', dict(bloom='early spring', flower='pink')),
 ('crabapple', 'Flowering crabapple', 'Malus spp.', 'flowering_tree', (15, 25), (15, 25), (4, 8), 'small_round', 'northeast midwest ga_mountains', 'medium', dict(bloom='spring', flower='pink')),
 ('jacaranda', 'Jacaranda', 'Jacaranda mimosifolia', 'flowering_tree', (25, 40), (15, 30), (10, 11), 'spreading', 'florida mediterranean', 'medium', dict(bloom='late spring', flower='lavender')),
 ('desert_willow', 'Desert willow', 'Chilopsis linearis', 'flowering_tree', (15, 25), (15, 25), (7, 11), 'vase', 'desert_sw', 'dry', dict(bloom='summer', flower='pink')),
 # fruit
 ('apple', 'Apple (semi-dwarf)', 'Malus domestica', 'fruit_tree', (12, 15), (12, 15), (4, 8), 'small_round', 'ga_mountains northeast midwest pacific_nw', 'medium', dict(bloom='spring', flower='white', fruit='red', orchard_spacing_ft=15)),
 ('peach', 'Peach', 'Prunus persica', 'fruit_tree', (15, 20), (15, 20), (5, 9), 'vase', 'ga_piedmont ga_coastal', 'medium', dict(bloom='early spring', flower='pink', fruit='peach', orchard_spacing_ft=20)),
 ('pear', 'Pear', 'Pyrus communis', 'fruit_tree', (15, 25), (12, 15), (4, 9), 'upright', 'ga_piedmont northeast pacific_nw', 'medium', dict(bloom='spring', flower='white', orchard_spacing_ft=18)),
 ('orange', 'Sweet orange', 'Citrus sinensis', 'fruit_tree', (15, 25), (15, 20), (9, 11), 'small_round', 'florida mediterranean', 'medium', dict(evergreen=True, fruit='orange', orchard_spacing_ft=20)),
 ('olive', 'Olive', 'Olea europaea', 'fruit_tree', (20, 30), (20, 30), (8, 11), 'small_round', 'mediterranean desert_sw', 'dry', dict(evergreen=True, orchard_spacing_ft=20)),
 ('fig', 'Common fig', 'Ficus carica', 'fruit_tree', (10, 30), (10, 30), (7, 11), 'small_round', 'ga_coastal ga_piedmont mediterranean', 'medium', {}),
 ('grape', 'Grape vine (trellised)', 'Vitis vinifera / V. rotundifolia', 'vine', (5, 6), (6, 8), (6, 10), 'vine', 'ga_piedmont ga_coastal mediterranean pacific_nw', 'medium', dict(row_spacing_ft=9, vine_spacing_ft=6)),
 # palms and tropicals
 ('sabal_palm', 'Sabal (cabbage) palm', 'Sabal palmetto', 'palm', (40, 50), (10, 15), (8, 11), 'palm', 'ga_coastal florida', 'medium', {}),
 ('coconut_palm', 'Coconut palm', 'Cocos nucifera', 'palm', (50, 80), (20, 25), (10, 11), 'palm', 'florida tropical', 'medium', {}),
 ('queen_palm', 'Queen palm', 'Syagrus romanzoffiana', 'palm', (25, 40), (15, 20), (9, 11), 'palm', 'florida mediterranean', 'medium', {}),
 ('date_palm', 'Date palm', 'Phoenix dactylifera', 'palm', (50, 80), (20, 40), (9, 11), 'palm', 'desert_sw', 'dry', {}),
 ('sago_palm', 'Sago palm', 'Cycas revoluta', 'palm', (3, 10), (3, 10), (8, 11), 'palm_low', 'ga_coastal florida', 'medium', {}),
 ('bird_of_paradise', 'Bird of paradise', 'Strelitzia reginae', 'perennial', (3, 5), (3, 5), (10, 12), 'clump', 'florida tropical mediterranean', 'medium', dict(bloom='all year', flower='orange')),
 ('bamboo', 'Clumping bamboo', 'Bambusa spp.', 'grass', (15, 30), (8, 15), (8, 11), 'column', 'florida tropical', 'wet', {}),
 ('mangrove', 'Red mangrove', 'Rhizophora mangle', 'aquatic', (20, 40), (15, 30), (10, 12), 'spreading', 'florida tropical', 'wet', {}),
 # shrubs
 ('boxwood', 'Boxwood', 'Buxus spp.', 'shrub', (2, 4), (2, 4), (5, 8), 'round', 'ga_piedmont ga_mountains northeast', 'medium', dict(evergreen=True, prunable=True)),
 ('azalea', 'Southern indica azalea', 'Rhododendron indica hybrids', 'shrub', (4, 6), (4, 6), (7, 9), 'flowering', 'ga_piedmont ga_coastal', 'medium', dict(bloom='spring', flower='pink')),
 ('hydrangea', 'Bigleaf hydrangea', 'Hydrangea macrophylla', 'shrub', (3, 6), (3, 6), (5, 9), 'flowering', 'ga_piedmont ga_coastal northeast pacific_nw', 'wet', dict(bloom='summer', flower='blue')),
 ('gardenia', 'Gardenia', 'Gardenia jasminoides', 'shrub', (4, 6), (4, 6), (7, 11), 'flowering', 'ga_coastal ga_piedmont florida', 'medium', dict(evergreen=True, bloom='late spring', flower='white')),
 ('camellia', 'Camellia', 'Camellia japonica', 'shrub', (7, 12), (5, 10), (7, 9), 'flowering', 'ga_piedmont ga_coastal', 'medium', dict(evergreen=True, bloom='winter', flower='red')),
 ('dwarf_yaupon', 'Dwarf yaupon holly', "Ilex vomitoria 'Nana'", 'shrub', (3, 5), (3, 5), (7, 10), 'round', 'ga_piedmont ga_coastal', 'dry', dict(evergreen=True, prunable=True)),
 ('loropetalum', 'Loropetalum', 'Loropetalum chinense', 'shrub', (4, 6), (4, 6), (7, 9), 'flowering', 'ga_piedmont ga_coastal', 'medium', dict(evergreen=True, bloom='spring', flower='pink')),
 ('indian_hawthorn', 'Indian hawthorn', 'Rhaphiolepis indica', 'shrub', (3, 5), (3, 5), (8, 11), 'round', 'ga_coastal florida', 'dry', dict(evergreen=True)),
 ('nandina', 'Nandina', 'Nandina domestica', 'shrub', (4, 6), (2, 4), (6, 9), 'upright_shrub', 'ga_piedmont ga_coastal', 'medium', {}),
 ('knock_out_rose', 'Knock Out rose', "Rosa 'Radrazz'", 'shrub', (3, 4), (3, 4), (5, 11), 'flowering', 'ga_piedmont ga_coastal northeast midwest', 'medium', dict(bloom='spring to frost', flower='cherry red')),
 ('lavender', 'English lavender', 'Lavandula angustifolia', 'shrub', (1, 3), (2, 4), (5, 8), 'flowering', 'mediterranean pacific_nw desert_sw', 'dry', dict(bloom='summer', flower='lavender')),
 ('privet_hedge', 'Privet (hedge)', 'Ligustrum spp.', 'shrub', (8, 12), (6, 10), (6, 10), 'hedge', 'ga_piedmont ga_coastal', 'medium', dict(prunable=True)),
 ('cherry_laurel', 'Cherry laurel (hedge)', 'Prunus laurocerasus', 'shrub', (10, 18), (5, 10), (6, 8), 'hedge', 'ga_piedmont northeast', 'medium', dict(evergreen=True, screen=True)),
 ('oleander', 'Oleander', 'Nerium oleander', 'shrub', (6, 12), (6, 12), (8, 11), 'flowering', 'ga_coastal florida desert_sw mediterranean', 'dry', dict(bloom='summer', flower='pink')),
 ('creosote_bush', 'Creosote bush', 'Larrea tridentata', 'shrub', (3, 10), (3, 8), (8, 11), 'desert_shrub', 'desert_sw', 'dry', {}),
 ('blueberry', 'Rabbiteye blueberry', 'Vaccinium virgatum', 'shrub', (6, 10), (4, 6), (7, 9), 'round', 'ga_piedmont ga_coastal', 'medium', dict(fruit='blue')),
 # perennials, flowers, grasses, groundcover
 ('black_eyed_susan', 'Black-eyed Susan', 'Rudbeckia hirta', 'perennial', (1, 3), (1, 2), (3, 9), 'flowers', 'ga_piedmont ga_coastal midwest prairie northeast', 'dry', dict(bloom='summer', flower='yellow')),
 ('coneflower', 'Purple coneflower', 'Echinacea purpurea', 'perennial', (2, 4), (1.5, 2), (3, 8), 'flowers', 'ga_piedmont midwest prairie northeast', 'dry', dict(bloom='summer', flower='purple')),
 ('daylily', 'Daylily', 'Hemerocallis spp.', 'perennial', (1, 3), (1, 3), (3, 9), 'flowers', 'ga_piedmont ga_coastal northeast midwest', 'medium', dict(bloom='summer', flower='orange')),
 ('hosta', 'Hosta', 'Hosta spp.', 'perennial', (1, 2.5), (1.5, 4), (3, 9), 'clump', 'ga_piedmont ga_mountains northeast midwest', 'wet', {}),
 ('lantana', 'Lantana', 'Lantana camara', 'perennial', (2, 4), (3, 5), (8, 11), 'flowers', 'ga_coastal florida desert_sw', 'dry', dict(bloom='summer', flower='orange')),
 ('salvia', 'Salvia', 'Salvia spp.', 'perennial', (1.5, 3), (1.5, 2), (5, 10), 'flowers', 'ga_piedmont desert_sw mediterranean', 'dry', dict(bloom='summer', flower='blue')),
 ('tulip', 'Tulip', 'Tulipa spp.', 'perennial', (1, 2), (.3, .5), (3, 8), 'flowers', 'northeast midwest pacific_nw', 'medium', dict(bloom='spring', flower='red')),
 ('sunflower', 'Sunflower', 'Helianthus annuus', 'perennial', (5, 10), (1.5, 3), (2, 11), 'flowers', 'prairie midwest', 'dry', dict(bloom='summer', flower='yellow')),
 ('wildflower_mix', 'Wildflower meadow mix', 'mixed natives', 'perennial', (1, 3), (1, 2), (3, 10), 'flowers', 'ga_piedmont ga_coastal midwest prairie northeast', 'dry', dict(bloom='spring to fall', flower='mixed')),
 ('muhly_grass', 'Pink muhly grass', 'Muhlenbergia capillaris', 'grass', (3, 4), (3, 4), (6, 10), 'ornamental_grass', 'ga_piedmont ga_coastal', 'dry', dict(bloom='autumn', flower='pink')),
 ('fountain_grass', 'Fountain grass', 'Pennisetum alopecuroides', 'grass', (2, 3), (2, 3), (5, 9), 'ornamental_grass', 'ga_piedmont northeast midwest', 'medium', {}),
 ('switchgrass', 'Switchgrass', 'Panicum virgatum', 'grass', (3, 6), (2, 3), (5, 9), 'ornamental_grass', 'ga_piedmont prairie midwest', 'medium', {}),
 ('pampas_grass', 'Pampas grass', 'Cortaderia selloana', 'grass', (8, 12), (6, 8), (7, 10), 'ornamental_grass', 'ga_coastal mediterranean', 'dry', {}),
 ('little_bluestem', 'Little bluestem', 'Schizachyrium scoparium', 'grass', (2, 4), (1.5, 2), (3, 9), 'ornamental_grass', 'prairie midwest ga_piedmont', 'dry', {}),
 ('sea_oats', 'Sea oats', 'Uniola paniculata', 'grass', (3, 6), (1, 2), (7, 10), 'ornamental_grass', 'ga_coastal florida', 'dry', {}),
 ('cattail', 'Cattail', 'Typha latifolia', 'aquatic', (4, 8), (2, 3), (3, 10), 'reeds', 'ga_piedmont ga_coastal midwest northeast florida', 'wet', {}),
 ('soft_rush', 'Soft rush', 'Juncus effusus', 'aquatic', (2, 4), (2, 3), (4, 9), 'reeds', 'ga_piedmont ga_coastal northeast', 'wet', {}),
 ('sawgrass', 'Sawgrass', 'Cladium jamaicense', 'aquatic', (3, 9), (2, 4), (8, 11), 'reeds', 'florida ga_coastal', 'wet', {}),
 ('liriope', 'Liriope', 'Liriope muscari', 'groundcover', (1, 1.5), (1, 1.5), (5, 10), 'tuft', 'ga_piedmont ga_coastal', 'medium', dict(bloom='late summer', flower='purple')),
 ('mondo_grass', 'Mondo grass', 'Ophiopogon japonicus', 'groundcover', (.5, .75), (.75, 1), (6, 11), 'tuft', 'ga_piedmont ga_coastal', 'medium', {}),
 ('christmas_fern', 'Christmas fern', 'Polystichum acrostichoides', 'groundcover', (1, 2), (1, 2), (3, 9), 'fern', 'ga_piedmont ga_mountains northeast', 'wet', {}),
 ('sword_fern', 'Western sword fern', 'Polystichum munitum', 'groundcover', (2, 4), (3, 4), (5, 9), 'fern', 'pacific_nw', 'wet', {}),
 # desert
 ('saguaro', 'Saguaro cactus', 'Carnegiea gigantea', 'cactus', (15, 50), (5, 10), (9, 11), 'saguaro', 'desert_sw', 'dry', {}),
 ('barrel_cactus', 'Barrel cactus', 'Ferocactus spp.', 'cactus', (1, 5), (1, 2), (9, 11), 'barrel', 'desert_sw', 'dry', {}),
 ('prickly_pear', 'Prickly pear', 'Opuntia spp.', 'cactus', (2, 6), (3, 10), (4, 11), 'pad', 'desert_sw prairie', 'dry', {}),
 ('ocotillo', 'Ocotillo', 'Fouquieria splendens', 'cactus', (8, 20), (5, 15), (8, 11), 'ocotillo', 'desert_sw', 'dry', {}),
 ('agave', 'Century plant', 'Agave americana', 'cactus', (3, 6), (6, 10), (8, 11), 'agave', 'desert_sw mediterranean', 'dry', {}),
 ('yucca', 'Spanish dagger yucca', 'Yucca gloriosa', 'cactus', (3, 8), (3, 5), (6, 11), 'agave', 'desert_sw ga_coastal', 'dry', {}),
 ('palo_verde', 'Palo verde', 'Parkinsonia florida', 'deciduous_tree', (20, 30), (20, 30), (8, 11), 'spreading', 'desert_sw', 'dry', dict(bloom='spring', flower='yellow')),
 ('mesquite', 'Honey mesquite', 'Prosopis glandulosa', 'deciduous_tree', (20, 30), (20, 40), (7, 11), 'spreading', 'desert_sw prairie', 'dry', {}),
 ('joshua_tree', 'Joshua tree', 'Yucca brevifolia', 'cactus', (15, 40), (10, 30), (6, 10), 'ocotillo', 'desert_sw', 'dry', {}),
 ('sagebrush', 'Big sagebrush', 'Artemisia tridentata', 'shrub', (2, 6), (2, 6), (4, 9), 'desert_shrub', 'desert_sw mountain_west', 'dry', {}),
]

# form -> stand-in kit piece (approved trees/rocks; shrubs and cacti kits await Edgar's look review) or None = placeholder
STANDIN = dict(upright=['scn_trees#maple_a', 'scn_trees#maple_b'], broad=['scn_trees#oak_a', 'scn_trees#oak_b'],
               spreading=['scn_trees#cottonwood_a', 'scn_trees#cottonwood_b'], slender=['scn_trees#birch_a', 'scn_trees#birch_b'],
               small_round=['scn_trees#oak_b'], vase=['scn_trees#maple_b'], pyramid=['scn_trees#spruce_a', 'scn_trees#fir_a'],
               pyramid_broad=['scn_trees#fir_b'], column=['scn_trees#spruce_b'], pine=['scn_trees#pine_a', 'scn_trees#pine_b'],
               round=['scn_shrubs#bush_round'], flowering=['scn_shrubs#bush_flowering'], hedge=['scn_shrubs#hedge'], upright_shrub=['scn_shrubs#bush_round'],
               desert_shrub=['scn_shrubs#sagebrush'], ornamental_grass=['scn_shrubs#grass_tall'], tuft=['scn_shrubs#grass_tuft'], fern=['scn_shrubs#fern'],
               flowers=['scn_shrubs#wildflowers'], reeds=['scn_shrubs#reeds'], clump=['scn_shrubs#fern'],
               saguaro=['scn_cacti#saguaro_tall', 'scn_cacti#saguaro_young'], barrel=['scn_cacti#barrel'], pad=['scn_cacti#prickly_pear'],
               ocotillo=['scn_cacti#ocotillo'], agave=['scn_cacti#agave'], palm=None, palm_low=None, vine=None)

REGIONS = [
 dict(id='ga_piedmont', name='Georgia Piedmont (Atlanta, Athens, Macon)', state='GA', zones=[7, 8], climate='humid subtropical', soil='red clay', first=True),
 dict(id='ga_coastal', name='Georgia Coastal Plain and coast (Savannah, Valdosta, Golden Isles)', state='GA', zones=[8, 9], climate='humid subtropical, coastal', soil='sandy loam'),
 dict(id='ga_mountains', name='North Georgia mountains (Blue Ridge)', state='GA', zones=[6, 7], climate='humid continental-subtropical', soil='rocky loam'),
 dict(id='florida', name='Florida', zones=[9, 11], climate='subtropical to tropical', soil='sand'),
 dict(id='tropical', name='Tropical (Caribbean, Hawaii, South Florida keys)', zones=[11, 12], climate='tropical', soil='volcanic / coral sand'),
 dict(id='northeast', name='US Northeast', zones=[4, 7], climate='humid continental', soil='loam'),
 dict(id='midwest', name='US Midwest', zones=[4, 6], climate='humid continental', soil='prairie loam'),
 dict(id='prairie', name='Great Plains prairie', zones=[4, 7], climate='semi-arid continental', soil='deep loam'),
 dict(id='mountain_west', name='Rocky Mountain West', zones=[3, 6], climate='semi-arid montane', soil='rocky'),
 dict(id='desert_sw', name='Desert Southwest (Phoenix, Tucson, Las Vegas)', zones=[8, 10], climate='hot desert', soil='caliche / decomposed granite'),
 dict(id='mediterranean', name='Mediterranean (coastal California, southern Europe)', zones=[9, 10], climate='dry-summer subtropical', soil='loam'),
 dict(id='pacific_nw', name='Pacific Northwest', zones=[7, 9], climate='oceanic', soil='forest loam'),
]

out = []
for sid, name, bot, group, h, sp, z, form, regions, water, ex in S:
    e = dict(id=sid, name=name, botanical=bot, group=group, height_m=[round(h[0] * FT, 2), round(h[1] * FT, 2)],
             spread_m=[round(sp[0] * FT, 2), round(sp[1] * FT, 2)], zones=list(z), form=form, regions=regions.split(), water=water,
             size_basis=BASIS, standin=STANDIN[form], model=None)
    e.update(ex); out.append(e)
known = {r['id'] for r in REGIONS}
for e in out:
    bad = [r for r in e['regions'] if r not in known]; assert not bad, (e['id'], bad)
with open(os.path.join(ROOT, 'host', 'public', 'landscape', 'data', 'species.json'), 'w') as f:
    json.dump(dict(_doc=__doc__.strip().split('\n\n')[0] + ' ' + __doc__.strip().split('\n\n')[1].split('    python')[0].strip(), species=out), f, indent=1)
with open(os.path.join(ROOT, 'host', 'public', 'landscape', 'data', 'regions.json'), 'w') as f:
    json.dump(dict(_doc='Regions the landscape generator knows; Georgia first (work order section 26). zones = USDA hardiness zones.', regions=REGIONS), f, indent=1)
print(len(out), 'species,', len(REGIONS), 'regions')
