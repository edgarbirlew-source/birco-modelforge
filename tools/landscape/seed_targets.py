"""One-time seed of the Landscape Library master target list (lane 1, 2026-11-29).

Run once to create library/landscape/registry.json. After that the registry JSON is the
source of truth: lanes edit entries there and `python tools/landscape/registry.py check`
keeps it honest. Re-running this script refuses to overwrite an existing registry.

Line format:  Common name | Scientific name | flags | prior work (optional)
Flags (draft, from general botanical knowledge, NOT verified -> provenance draft_unverified):
  N native to the Southeast US   U native to the US/N. America but not the Southeast
  X not native to the US         ? mixed / generic set / not applicable
  I listed as invasive in Georgia (GA-EPPC / UGA lists) per draft knowledge
  V invasive status in Georgia needs checking
  G Georgia / Southeast priority (commonly seen there)   S specialist / lower priority
  P proposed by lane 1 (not named in Edgar's work order text received)
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "library", "landscape", "registry.json")

# category code -> (title, owning lane, work-order section, kind)
CATS = {
 "tdec": ("Deciduous trees", "trees", "3", "plant"),
 "tevg": ("Evergreen and coniferous trees", "trees", "4", "plant"),
 "torn": ("Flowering and ornamental trees", "trees", "5", "plant"),
 "tfru": ("Fruit and agricultural trees", "trees", "6", "plant"),
 "trop": ("Tropical and exotic vegetation", "trees", "7", "plant"),
 "shrb": ("Shrubs, bushes and hedges", "shrubs_flowers_grass", "8", "plant"),
 "flwr": ("Flowers", "shrubs_flowers_grass", "9", "plant"),
 "turf": ("Turf grasses", "shrubs_flowers_grass", "10", "plant"),
 "grso": ("Natural and ornamental grasses", "shrubs_flowers_grass", "10", "plant"),
 "gcov": ("Groundcover", "shrubs_flowers_grass", "10", "plant"),
 "dsrt": ("Desert and arid vegetation", "shrubs_flowers_grass", "11", "plant"),
 "aqua": ("Aquatic and wetland vegetation", "shrubs_flowers_grass", "12", "plant"),
 "vine": ("Vines and climbers", "shrubs_flowers_grass", "7 (jungle vines) / proposed", "plant"),
 "dead": ("Dead wood and forest floor", "rocks_terrain_water", "proposed", "natural_object"),
 "fung": ("Fungi, moss and lichen", "shrubs_flowers_grass", "proposed", "plant"),
 "rock": ("Rocks and geology", "rocks_terrain_water", "proposed (text cut off)", "natural_object"),
 "terr": ("Terrain surfaces and landforms", "rocks_terrain_water", "proposed (text cut off)", "terrain"),
 "watr": ("Water features", "rocks_terrain_water", "proposed (text cut off)", "water"),
 "asmb": ("Planting and landscape assemblies", "assemblies_generator", "8-11 assemblies / proposed", "assembly"),
}

DATA = """
[tdec]
Red maple|Acer rubrum|NG|scn_trees:maple (generic stylised)
Sugar maple|Acer saccharum|NG
Silver maple|Acer saccharinum|N
Japanese maple, upright|Acer palmatum|XG
Norway maple|Acer platanoides|XV
Autumn Blaze maple|Acer x freemanii 'Jeffersred'|?G
White oak|Quercus alba|NG|scn_trees:oak (generic stylised)
Northern red oak|Quercus rubra|NG
Live oak|Quercus virginiana|NG
Water oak|Quercus nigra|NG
Willow oak|Quercus phellos|NG
Pin oak|Quercus palustris|N
Bur oak|Quercus macrocarpa|N
Southern red oak|Quercus falcata|NG
Laurel oak|Quercus laurifolia|NGP
Chestnut oak|Quercus montana|NGP
Post oak|Quercus stellata|NGP
American elm|Ulmus americana|NG
Winged elm|Ulmus alata|NGP
Lacebark elm|Ulmus parvifolia|XGP
Paper birch|Betula papyrifera|U|scn_trees:birch (generic stylised)
River birch|Betula nigra|NG
Weeping birch|Betula pendula 'Youngii'|X
American beech|Fagus grandifolia|NG
American sycamore|Platanus occidentalis|NG
London plane|Platanus x acerifolia|XP
Sweetgum|Liquidambar styraciflua|NG
Tulip poplar|Liriodendron tulipifera|NG
Eastern cottonwood|Populus deltoides|N|scn_trees:cottonwood (generic stylised)
Quaking aspen|Populus tremuloides|U
Mockernut hickory|Carya tomentosa|NG
Pecan|Carya illinoinensis|NG
Black walnut|Juglans nigra|NG
American chestnut|Castanea dentata|N
White ash|Fraxinus americana|NG
Black gum|Nyssa sylvatica|NG
Water tupelo|Nyssa aquatica|NGP
Sugarberry (southern hackberry)|Celtis laevigata|NG
Sassafras|Sassafras albidum|NG
Southern catalpa|Catalpa bignonioides|NG
Ginkgo|Ginkgo biloba|XG
Black locust|Robinia pseudoacacia|NG
Honey locust|Gleditsia triacanthos|NGP
Weeping willow|Salix babylonica|XG
Black willow|Salix nigra|NG
Bald cypress|Taxodium distichum|NG
Box elder|Acer negundo|NGP
American basswood|Tilia americana|NGP
American hornbeam (ironwood)|Carpinus caroliniana|NGP
Black cherry|Prunus serotina|NGP
Sourwood|Oxydendrum arboreum|NGP
Chinese pistache|Pistacia chinensis|XGP
Japanese zelkova|Zelkova serrata|XGP
Chinese tallow|Triadica sebifera|XIGP
Chinaberry|Melia azedarach|XIGP
Tree of heaven|Ailanthus altissima|XIGP
Princess tree|Paulownia tomentosa|XIGP
[tevg]
Loblolly pine|Pinus taeda|NG|scn_trees:pine (generic stylised)
Longleaf pine|Pinus palustris|NG
Shortleaf pine|Pinus echinata|NG
Eastern white pine|Pinus strobus|NG
Virginia pine|Pinus virginiana|NG
Slash pine|Pinus elliottii|NG
Spruce pine|Pinus glabra|NGP
Ponderosa pine|Pinus ponderosa|U
Lodgepole pine|Pinus contorta|US
Scots pine|Pinus sylvestris|X
Austrian pine|Pinus nigra|X
Japanese black pine|Pinus thunbergii|X
Colorado blue spruce|Picea pungens|U
Norway spruce|Picea abies|X|scn_trees:spruce (generic stylised)
White spruce|Picea glauca|U
Douglas fir|Pseudotsuga menziesii|U
Fraser fir|Abies fraseri|NG|scn_trees:fir, snowy fir (generic stylised)
Balsam fir|Abies balsamea|U
Noble fir|Abies procera|US
Eastern hemlock|Tsuga canadensis|NG
Western hemlock|Tsuga heterophylla|US
Eastern red cedar|Juniperus virginiana|NG
Western red cedar|Thuja plicata|US
Deodar cedar|Cedrus deodara|XG
Leyland cypress|x Cuprocyparis leylandii|XG
Italian cypress|Cupressus sempervirens|X
Arizona cypress|Cupressus arizonica|UG
Atlantic white cedar|Chamaecyparis thyoides|NP
Japanese cedar (cryptomeria)|Cryptomeria japonica|XGP
American arborvitae|Thuja occidentalis|U
Green Giant arborvitae|Thuja standishii x plicata 'Green Giant'|XGP
Rocky Mountain juniper|Juniperus scopulorum|U
Coast redwood|Sequoia sempervirens|US
Giant sequoia|Sequoiadendron giganteum|US
Southern magnolia|Magnolia grandiflora|NG
Sweetbay magnolia|Magnolia virginiana|NGP
American holly|Ilex opaca|NG
Cherry laurel|Prunus caroliniana|NGP
Southern red bay|Persea borbonia|NGP
Japanese yew (podocarpus)|Podocarpus macrophyllus|XGP
[torn]
Flowering dogwood|Cornus florida|NG
Pink dogwood|Cornus florida f. rubra|NG
Kousa dogwood|Cornus kousa|X
Eastern redbud|Cercis canadensis|NG
Crape myrtle|Lagerstroemia indica|XG
Japanese cherry blossom|Prunus serrulata 'Kwanzan' / Prunus x yedoensis|XG
Weeping cherry|Prunus x subhirtella 'Pendula'|XG
Flowering pear (Bradford / Callery)|Pyrus calleryana|XIG
Crabapple|Malus spp.|?G
Saucer magnolia|Magnolia x soulangeana|XG
Star magnolia|Magnolia stellata|X
Japanese snowbell|Styrax japonicus|X
Golden rain tree|Koelreuteria paniculata|XV
Mimosa|Albizia julibrissin|XIG
Jacaranda|Jacaranda mimosifolia|XS
Royal poinciana|Delonix regia|XS
Desert willow|Chilopsis linearis|U
Wisteria, tree form|Wisteria sinensis|XIG
Japanese maple, laceleaf (dissectum)|Acer palmatum var. dissectum|XG
Red buckeye|Aesculus pavia|NGP
Fringe tree|Chionanthus virginicus|NGP
[tfru]
Apple|Malus domestica|XG
Peach|Prunus persica|XG
Pear|Pyrus communis|X
Plum|Prunus domestica|X
Chickasaw plum|Prunus angustifolia|NGP
Sweet cherry|Prunus avium|X
Sweet orange|Citrus x sinensis|X
Satsuma mandarin|Citrus unshiu|XGP
Lemon|Citrus x limon|X
Lime|Citrus x aurantiifolia|X
Grapefruit|Citrus x paradisi|X
Fig|Ficus carica|XG
Olive|Olea europaea|X
Avocado|Persea americana|X
Mango|Mangifera indica|XS
Pomegranate|Punica granatum|X
American persimmon|Diospyros virginiana|NG
Red mulberry|Morus rubra|NG
Apricot|Prunus armeniaca|X
Loquat|Eriobotrya japonica|XGP
Pawpaw|Asimina triloba|NGP
Mayhaw|Crataegus aestivalis|NGP
[trop]
Coconut palm|Cocos nucifera|X
Royal palm|Roystonea regia|N
Queen palm|Syagrus romanzoffiana|X
Date palm|Phoenix dactylifera|X
Mexican fan palm|Washingtonia robusta|X
Sabal palm (cabbage palmetto)|Sabal palmetto|NG
Canary Island date palm|Phoenix canariensis|XG
Areca palm|Dypsis lutescens|X
Sago palm|Cycas revoluta|XG
Foxtail palm|Wodyetia bifurcata|XS
Windmill palm|Trachycarpus fortunei|XGP
Pindo palm|Butia capitata|XGP
Saw palmetto|Serenoa repens|NGP
Dwarf palmetto|Sabal minor|NGP
Needle palm|Rhapidophyllum hystrix|NGP
Golden bamboo|Phyllostachys aurea|XVG
Giant bamboo|Dendrocalamus giganteus|XS
Banana plant|Musa acuminata|XG
Bird of paradise|Strelitzia reginae|X
Elephant ears|Colocasia esculenta|XVG
Monstera|Monstera deliciosa|X
Tree philodendron|Thaumatophyllum bipinnatifidum|X
Tropical fern (Boston / sword fern)|Nephrolepis exaltata|?
Australian tree fern|Sphaeropteris cooperi|XS
Bromeliad|Aechmea / Neoregelia spp.|X
Red mangrove|Rhizophora mangle|N
Banyan|Ficus benghalensis|XS
Baobab|Adansonia digitata|XS
Umbrella thorn acacia|Vachellia tortilis|XS
Eucalyptus|Eucalyptus globulus|X
Rainbow eucalyptus|Eucalyptus deglupta|XS
Tropical groundcover set|mixed|?
[shrb]
Boxwood|Buxus sempervirens / B. microphylla|XG|scn_shrubs:clipped hedge (generic stylised)
Azalea, evergreen hybrid|Rhododendron (Kurume / Southern Indica)|XG|scn_shrubs:flowering bush (generic stylised)
Piedmont azalea (native)|Rhododendron canescens|NGP
Rhododendron|Rhododendron catawbiense|NG
Bigleaf hydrangea|Hydrangea macrophylla|XG
Oakleaf hydrangea|Hydrangea quercifolia|NGP
Gardenia|Gardenia jasminoides|XG
Camellia|Camellia japonica|XG
Sasanqua camellia|Camellia sasanqua|XGP
Chinese holly|Ilex cornuta|XG
Japanese holly|Ilex crenata|XG
Yaupon holly|Ilex vomitoria|NG
Dwarf yaupon|Ilex vomitoria 'Nana'|NG
Inkberry|Ilex glabra|NGP
Loropetalum|Loropetalum chinense|XG
Indian hawthorn|Rhaphiolepis indica|XG
Nandina|Nandina domestica|XIG
Glossy abelia|Abelia x grandiflora|XG
Japanese spirea|Spiraea japonica|XV
Forsythia|Forsythia x intermedia|XG
Sweet viburnum|Viburnum odoratissimum|XG
Chinese privet|Ligustrum sinense|XIG
Japanese ligustrum|Ligustrum japonicum|XVG
Japanese barberry|Berberis thunbergii|XV
Burning bush|Euonymus alatus|XV
Butterfly bush|Buddleja davidii|XV
Rose bush (hybrid tea)|Rosa hybrid tea|XG
Knock Out rose|Rosa 'Radrazz'|XG
English lavender|Lavandula angustifolia|X
Rosemary|Salvia rosmarinus|XG
Garden sage|Salvia officinalis|X
Chinese juniper shrub|Juniperus chinensis|XG
Dwarf arborvitae|Thuja occidentalis 'Danica'|U
Dwarf Alberta spruce|Picea glauca 'Conica'|U
Mugo pine|Pinus mugo|X
Pittosporum|Pittosporum tobira|XG
Oleander|Nerium oleander|X
Red tip photinia|Photinia x fraseri|XG
Japanese euonymus|Euonymus japonicus|XV
American elderberry|Sambucus canadensis|NG
Rabbiteye blueberry|Vaccinium virgatum|NG
Blackberry bush|Rubus argutus|NG
Red raspberry|Rubus idaeus|U
Wax myrtle|Morella cerifera|NGP
American beautyberry|Callicarpa americana|NGP
Sweetshrub|Calycanthus floridus|NGP
Mountain laurel|Kalmia latifolia|NGP
Virginia sweetspire|Itea virginica|NGP
Sweet olive (tea olive)|Osmanthus fragrans|XGP
Japanese cleyera|Ternstroemia gymnanthera|XGP
Aucuba|Aucuba japonica|XGP
Fatsia|Fatsia japonica|XP
Big sagebrush|Artemisia tridentata|UP|scn_shrubs:sagebrush (generic stylised)
Generic round leafy bush|mixed|?P|scn_shrubs:round leafy bush (generic stylised)
[flwr]
Rose (stem and cluster)|Rosa spp.|X
Tulip|Tulipa gesneriana|X
Daffodil|Narcissus pseudonarcissus|XG
Sunflower|Helianthus annuus|U
Shasta daisy|Leucanthemum x superbum|X
Marigold|Tagetes erecta / T. patula|XG
Petunia|Petunia x atkinsiana|XG
Pansy|Viola x wittrockiana|XG
Impatiens|Impatiens walleriana|XG
Wax begonia|Begonia semperflorens-cultorum|XG
Geranium|Pelargonium x hortorum|X
Chrysanthemum|Chrysanthemum x morifolium|XG
Asiatic lily|Lilium (Asiatic hybrids)|X
Daylily|Hemerocallis fulva|XVG
Bearded iris|Iris germanica|X
Moth orchid|Phalaenopsis spp.|XS
Peony|Paeonia lactiflora|X
Dahlia|Dahlia pinnata|X
Zinnia|Zinnia elegans|XG
Purple coneflower|Echinacea purpurea|NG
Black-eyed Susan|Rudbeckia hirta|NG
Snapdragon|Antirrhinum majus|X
Cosmos|Cosmos bipinnatus|X
Carnation|Dianthus caryophyllus|X
Tropical hibiscus|Hibiscus rosa-sinensis|X
Morning glory|Ipomoea purpurea|XV
Virginia bluebells|Mertensia virginica|N
Common blue violet|Viola sororia|NG
Corn poppy|Papaver rhoeas|X
Foxglove|Digitalis purpurea|X
New England aster|Symphyotrichum novae-angliae|N
Lantana|Lantana camara|XVG
Scarlet sage (salvia)|Salvia splendens|XG
Garden verbena|Verbena x hybrida|X
Hosta|Hosta spp.|XG
Lenten rose (hellebore)|Helleborus x hybridus|XG
Wildflower mix (Southeast natives)|mixed|?G|scn_shrubs:wildflower patch (generic stylised)
Goldenrod|Solidago spp.|NGP
Butterfly weed|Asclepias tuberosa|NGP
Lanceleaf coreopsis|Coreopsis lanceolata|NGP
Trillium|Trillium cuneatum|NGP
Cardinal flower|Lobelia cardinalis|NGP
Joe Pye weed|Eutrochium fistulosum|NGP
Wild columbine|Aquilegia canadensis|NGP
Canna lily|Canna x generalis|XGP
Annual vinca (Madagascar periwinkle)|Catharanthus roseus|XGP
Crocus|Crocus vernus|XP
Hyacinth|Hyacinthus orientalis|XP
Gladiolus|Gladiolus x hortulanus|XP
Bleeding heart|Lamprocapnos spectabilis|XP
Garden phlox|Phlox paniculata|NP
[turf]
Bermuda grass|Cynodon dactylon|XG
Zoysia grass|Zoysia japonica|XG
Tall fescue|Festuca arundinacea|XG
Kentucky bluegrass|Poa pratensis|X
St. Augustine grass|Stenotaphrum secundatum|XG
Centipede grass|Eremochloa ophiuroides|XG
Perennial ryegrass|Lolium perenne|XG
Bahia grass|Paspalum notatum|XGP
Artificial turf|synthetic|?
[grso]
Pampas grass|Cortaderia selloana|XVG|scn_shrubs:tall pampas-style grass (generic stylised)
Fountain grass|Pennisetum alopecuroides|XG
Maiden grass|Miscanthus sinensis|XVG
Switchgrass|Panicum virgatum|NG
Pink muhly grass|Muhlenbergia capillaris|NG
Blue fescue|Festuca glauca|X
Little bluestem|Schizachyrium scoparium|NG
Big bluestem|Andropogon gerardi|N
Tallgrass prairie mix|mixed|?
Savanna grass (red oat grass)|Themeda triandra|XS
Meadow grass mix|mixed|?G|scn_shrubs:grass tuft (generic stylised)
Tall field grass|mixed|?G
American beach grass|Ammophila breviligulata|U
Sea oats (dune grass)|Uniola paniculata|NG
Smooth cordgrass (marsh grass)|Spartina alterniflora|NG
Common reed|Phragmites australis|?VG|scn_shrubs:reeds (generic stylised)
Broadleaf cattail|Typha latifolia|NG|scn_shrubs:cattails (generic stylised)
Broomsedge|Andropogon virginicus|NGP
Wiregrass|Aristida beyrichiana|NGP
Johnsongrass|Sorghum halepense|XIGP
Cogongrass|Imperata cylindrica|XIGP
[gcov]
English ivy|Hedera helix|XIG
Creeping thyme|Thymus serpyllum|X
Creeping phlox|Phlox subulata|NG
Liriope|Liriope muscari|XG
Mondo grass|Ophiopogon japonicus|XG
Japanese pachysandra|Pachysandra terminalis|X
Periwinkle (vinca)|Vinca minor / V. major|XIG
White clover|Trifolium repens|XG
Sheet moss|Hypnum / Thuidium spp.|NG
Christmas fern|Polystichum acrostichoides|NG|scn_shrubs:fern (generic stylised)
Bugleweed (ajuga)|Ajuga reptans|X
Sedum (stonecrop)|Sedum spp.|?
Creeping juniper|Juniperus horizontalis|U
Wild strawberry|Fragaria virginiana|NG
Forest floor vegetation mix|mixed|?G
Asiatic jasmine|Trachelospermum asiaticum|XGP
Partridgeberry|Mitchella repens|NGP
[dsrt]
Saguaro cactus|Carnegiea gigantea|U|scn_cacti:saguaro (stylised, species-named)
Barrel cactus|Ferocactus wislizeni|U|scn_cacti:barrel (stylised, species-named)
Prickly pear cactus|Opuntia engelmannii|U|scn_cacti:prickly pear (stylised, species-named)
Eastern prickly pear|Opuntia humifusa|NGP
Cholla cactus|Cylindropuntia bigelovii|U
Organ pipe cactus|Stenocereus thurberi|US
Century plant (agave)|Agave americana|U|scn_cacti:agave (stylised, species-named)
Aloe|Aloe vera|X
Soaptree yucca|Yucca elata|U
Adam's needle yucca|Yucca filamentosa|NGP
Joshua tree|Yucca brevifolia|U
Ocotillo|Fouquieria splendens|U|scn_cacti:ocotillo (stylised, species-named)
Desert sage|Salvia dorrii|U
Creosote bush|Larrea tridentata|U
Honey mesquite|Prosopis glandulosa|U
Blue palo verde|Parkinsonia florida|U
Desert wildflower mix|mixed|?
Echeveria succulent|Echeveria spp.|X
Tumbleweed (Russian thistle)|Salsola tragus|X
Brittlebush (dry desert shrub)|Encelia farinosa|U
[aqua]
Fragrant water lily|Nymphaea odorata|NG
American lotus|Nelumbo lutea|NG
Duckweed|Lemna minor|N
Pondweed|Potamogeton spp.|N
Water hyacinth|Pontederia crassipes|XVG
Sawgrass|Cladium jamaicense|N
Black needlerush|Juncus roemerianus|NGP
Swamp understory set|mixed|?G
Floating vegetation mat|mixed|?
Tape grass (eelgrass)|Vallisneria americana|N
Turtle grass (seagrass)|Thalassia testudinum|NS
Giant kelp|Macrocystis pyrifera|US
Freshwater algae mat|mixed|?P
Spanish moss|Tillandsia usneoides|NGP
Pickerelweed|Pontederia cordata|NGP
Broadleaf arrowhead|Sagittaria latifolia|NP
Alligatorweed|Alternanthera philoxeroides|XIGP
Hydrilla|Hydrilla verticillata|XIGP
[vine]
Jungle liana set|mixed|?
Kudzu|Pueraria montana|XIGP
Japanese honeysuckle|Lonicera japonica|XIGP
Chinese wisteria vine|Wisteria sinensis (vine form)|XIGP
Carolina jessamine|Gelsemium sempervirens|NGP
Cherokee rose (Georgia state flower)|Rosa laevigata|XGP
Trumpet creeper|Campsis radicans|NGP
Virginia creeper|Parthenocissus quinquefolia|NGP
Muscadine grape|Vitis rotundifolia|NGP
Poison ivy|Toxicodendron radicans|NGP
Crossvine|Bignonia capreolata|NGP
Sweet autumn clematis|Clematis terniflora|XVP
Boston ivy|Parthenocissus tricuspidata|XP
Bougainvillea|Bougainvillea spectabilis|XP
Greenbrier|Smilax rotundifolia|NGP
Maypop passionflower|Passiflora incarnata|NGP
Climbing rose|Rosa (climbing hybrids)|XP
[dead]
Fallen hardwood log|n/a|?GP
Fallen pine log|n/a|?GP
Rotting mossy log|n/a|?GP
Cut tree stump|n/a|?GP
Snapped tree stump|n/a|?GP
Upturned root ball|n/a|?GP
Standing dead snag|n/a|?GP
Fallen branch set|n/a|?GP
Brush pile|n/a|?GP
Pine straw mulch|n/a|?GP
Oak leaf litter|n/a|?GP
Pine cone and acorn scatter|n/a|?GP
Hardwood mulch bed|n/a|?GP
Driftwood|n/a|?P
[fung]
Bracket (shelf) fungus|Trametes / Ganoderma spp.|?P
Fly agaric mushroom|Amanita muscaria|?P
Chanterelle cluster|Cantharellus spp.|?P
Puffball|Calvatia / Lycoperdon spp.|?P
Morel|Morchella spp.|?P
Oyster mushroom cluster|Pleurotus ostreatus|?P
Lichen patch (crustose and foliose)|mixed|?P
Reindeer lichen|Cladonia spp.|?P
[rock]
Granite boulder|n/a|?GP|scn_rocks:round boulder (stylised)
Granite flatrock outcrop|n/a|?GP|scn_rocks:outcrop (stylised)
Granite monadnock dome (distant)|n/a|?GP
Sandstone boulder|n/a|?P
Sandstone ledge|n/a|?P
Limestone boulder|n/a|?P
Limestone ledge|n/a|?P
Basalt column cluster|n/a|?P
Basalt boulder|n/a|?P
Slate slab|n/a|?P|scn_rocks:slab (stylised)
Shale ledge|n/a|?P
Quartz rock|n/a|?GP
Standing stone|n/a|?P|scn_rocks:standing stone (stylised)
Split boulder|n/a|?P|scn_rocks:split boulder (stylised)
Boulder cluster|n/a|?P|scn_rocks:cluster (stylised)
River cobble|n/a|?GP
River stone scatter|n/a|?GP
Pebble scatter|n/a|?P|scn_rocks:pebble scatter (stylised)
Gravel pile|n/a|?GP
Pea gravel bed|n/a|?GP
Crushed stone (#57) bed|n/a|?GP
Natural flagstone|n/a|?GP
Fieldstone|n/a|?GP
Landscape accent boulder|n/a|?GP
Granite cliff face section|n/a|?GP
Sandstone cliff face section|n/a|?P
Talus and scree|n/a|?P
Canyon wall section|n/a|?P
Sea stack|n/a|?P
Coastal barnacled rock|n/a|?P
Lava rock (scoria)|n/a|?P
Obsidian boulder|n/a|?P
Glacial erratic|n/a|?P
Stone cairn|n/a|?P
[terr]
Georgia red clay soil|n/a|?GP
Dark loam topsoil|n/a|?GP
Sandy soil|n/a|?GP
Beach sand|n/a|?GP
Desert sand|n/a|?P
Desert pavement|n/a|?P
Dry cracked mud|n/a|?P
Wet mud|n/a|?GP
Forest floor soil|n/a|?GP
Rocky mountain soil|n/a|?P
Snow surface|n/a|?P
Ice surface|n/a|?P
Gravel road surface|n/a|?GP
Red clay dirt road|n/a|?GP
Plowed field furrows|n/a|?GP
Hayfield stubble|n/a|?GP
Tidal mud flat|n/a|?GP
Eroded riverbank|n/a|?GP
Rolling hills patch|n/a|?GP
Distant mountain ridge|n/a|?P
Mesa|n/a|?P
Canyon|n/a|?P
Sand dune|n/a|?P
Coastal bluff|n/a|?P
Ravine and gully|n/a|?GP
[watr]
Natural pond|n/a|?GP
Lake shoreline|n/a|?GP
River section|n/a|?GP
Creek with riffles|n/a|?GP
Small waterfall|n/a|?GP
Large waterfall|n/a|?P
Rapids|n/a|?P
Blackwater swamp|n/a|?GP
Salt marsh tidal creek|n/a|?GP
Ocean shoreline with waves|n/a|?GP
Spring and seep|n/a|?P
Puddle set|n/a|?GP
Roadside drainage ditch|n/a|?GP
Retention pond|n/a|?GP
Beaver dam|n/a|?P
Frozen pond|n/a|?P
[asmb]
Maintained flower bed|mixed|?G
Island flower bed|mixed|?G
Landscape flower border|mixed|?G
Flower bouquet|mixed|?
Wildflower meadow|mixed|?G
Natural field|mixed|?G
Xeriscape garden|mixed|?
Desert vegetation scatter|mixed|?
Residential foundation planting|mixed|?GP
Privacy screen row|mixed|?GP
Formal hedge garden|mixed|?P
Commercial parking island planting|mixed|?GP
Tropical courtyard planting|mixed|?P
Rain garden|mixed|?GP
Pond edge planting|mixed|?GP
Forest edge transition|mixed|?GP
Loblolly pine plantation stand|mixed|?GP
Southern hardwood forest stand|mixed|?GP
Longleaf pine savanna|mixed|?GP
Cypress swamp stand|mixed|?GP
Coastal dune planting|mixed|?GP
Peach orchard rows|mixed|?GP
Pecan grove|mixed|?GP
Japanese garden|mixed|?P
Cottage garden|mixed|?P
"""

NAT = {"N": "native_southeast_us", "U": "native_us_not_southeast", "X": "not_native_us", "?": "not_applicable_or_mixed"}


def slug(s):
    s = s.lower().replace("&", "and")
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def main():
    if os.path.exists(OUT) and "--force" not in sys.argv:
        sys.exit(f"{OUT} exists; the registry is now the source of truth. Edit it instead.")
    entries, cat = [], None
    seen = set()
    for raw in DATA.strip().splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("["):
            cat = line.strip("[]"); continue
        parts = [p.strip() for p in line.split("|")]
        name, sci, flags = parts[0], parts[1], parts[2]
        prior = parts[3] if len(parts) > 3 else None
        aid = f"ls-{cat}-{slug(name)}"
        assert aid not in seen, aid
        seen.add(aid)
        title, lane, section, kind = CATS[cat]
        nat = next((NAT[c] for c in flags if c in NAT), "unknown")
        inv = "listed" if "I" in flags else ("verify" if "V" in flags else ("not_listed_draft" if kind == "plant" and nat != "not_applicable_or_mixed" else "not_applicable"))
        e = {
            "id": aid,
            "seq": len(entries) + 1,
            "name": name,
            "scientific_name": None if sci in ("n/a", "mixed") else sci,
            "category": cat,
            "kind": kind,
            "lane": lane,
            "source": "lane1_proposed" if "P" in flags else "work_order",
            "work_order_section": section if "P" not in flags else "proposed",
            "priority": 1 if "G" in flags else (3 if "S" in flags else 2),
            "status": "prototype" if prior else "planned",
            "status_evidence": [],
            "prior_work": [],
            "versions": [],
            "library_ids": [],
            "workbench": None,
            "species_profile": None,
            "references": [],
            "licence": {"geometry": None, "textures": None, "third_party": []},
            "dimensions": {
                "mature_height_m": None, "mature_spread_m": None, "trunk_dbh_m": None,
                "growth_rate": None, "nursery_sizes": None,
                "provenance": "needs_source", "sources": []},
            "region": {"usda_zones": None, "climates": [], "regions": ["southeast_us", "georgia"] if "G" in flags else [],
                       "provenance": "draft_unverified"},
            "native": {"status": nat, "invasive_georgia": inv, "provenance": "draft_unverified", "sources": []},
            "variations_planned": [],
            "aliases": [],
            "notes": "",
        }
        if prior:
            lib, what = prior.split(":", 1)
            e["prior_work"].append({"library_id": lib, "variant": what.split(" (")[0].strip(),
                                    "relation": "nearest_generic" if "generic" in what else "species_named",
                                    "quality": "stylised game kit, not built to Landscape Library standard"})
            e["status_evidence"].append({"type": "library_model", "ref": f"host/public/models/library.json#{lib}", "date": "2026-11-29"})
        entries.append(e)
    # cross-listed items in the work order (recorded once, alias kept)
    alias = {
        "ls-trop-banana-plant": ["Banana (fruit trees, section 6)"],
        "ls-trop-coconut-palm": ["Coconut (fruit trees, section 6)"],
        "ls-grso-common-reed": ["Reeds (aquatic, section 12)"],
        "ls-grso-broadleaf-cattail": ["Cattails (aquatic, section 12)"],
        "ls-grso-smooth-cordgrass": ["Marsh grasses (aquatic, section 12)"],
        "ls-tevg-american-holly": ["Holly (tree form)"],
        "ls-tevg-rocky-mountain-juniper": ["Juniper (tree, section 4)"],
        "ls-trop-red-mangrove": ["Mangrove roots (aquatic, section 12) = root variation"],
        "ls-tevg-american-arborvitae": ["Arborvitae (section 4)"],
        "ls-tdec-mockernut-hickory": ["Hickory (section 3)"],
        "ls-tdec-sugarberry": ["Hackberry (section 3)"],
        "ls-tdec-american-chestnut": ["Chestnut (section 3)"],
        "ls-tdec-paper-birch": ["Birch (section 3)"],
        "ls-trop-golden-bamboo": ["Bamboo (section 7)"],
        "ls-shrb-chinese-privet": ["Privet (section 8)"],
        "ls-shrb-japanese-ligustrum": ["Ligustrum (section 8)"],
        "ls-tdec-japanese-maple-upright": ["Japanese maple (section 3)"],
        "ls-torn-japanese-maple-laceleaf": ["Ornamental Japanese maple (section 5)"],
    }
    by = {e["id"]: e for e in entries}
    for k, v in alias.items():
        assert k in by, k
        by[k]["aliases"] = v
    reg = {
        "_doc": "BIRCO ModelForge Landscape Library master registry. One entry per BASE asset; procedural variations (season, growth stage, pruning, wind, colour) are NOT separate entries. ids are permanent: never rename or reuse; retire instead. Check with: python tools/landscape/registry.py check",
        "schema": "birco-landscape-asset-1",
        "created": "2026-11-29",
        "statuses": ["planned", "prototype", "researching", "reference_ready", "in_build", "candidate", "passed_review", "approved", "in_game", "blocked", "retired"],
        "categories": {k: {"title": v[0], "lane": v[1], "work_order_section": v[2], "kind": v[3]} for k, v in CATS.items()},
        "entries": entries,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(reg, f, indent=1)
        f.write("\n")
    print(len(entries), "entries ->", OUT)


if __name__ == "__main__":
    main()
