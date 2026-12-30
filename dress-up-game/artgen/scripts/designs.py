"""Every original outfit piece, described once. No artist, character or brand names are used anywhere."""
WHO = ("1girl, solo, adult woman, mature female, tall, slender, long legs, full body, standing, straight-on, facing viewer, looking at viewer, gentle smile, "
       "amber eyes, detailed eyes, long eyelashes, ")
END = ", simple background, soft lighting, delicate lineart, painterly shading, game character illustration"
NEG = ("holding, weapon, crossed arms, arms behind back, dynamic pose, from side, from below, child, loli, petite, chibi, big head, nsfw, cleavage, "
       "underwear, multiple views, cast shadow, floor, ground shadow, two heads, ")
UPDO = "dark brown hair, hair slicked back, low bun, forehead, "

DRESS = {
    "peony": "strapless blush pink ball gown, huge layered tulle skirt, peony flower appliques, rose gold embroidery, sparkling, fitted bodice, floor-length skirt, ruffles",
    "phoenix": "crimson red hanfu court dress, chinese clothes, gold phoenix embroidery, wide sleeves, long sleeves, layered skirt, golden sash, floor-length skirt, red and gold",
    "midnight": "midnight blue evening gown, off-shoulder, starry sky pattern, silver star embroidery, glittering gradient skirt, flowing long skirt, dark blue, sheer overlay",
    "jade": "pale jade green hanfu, chinese clothes, translucent wide sleeves, long sleeves, layered chiffon skirt, white inner layer, willow leaf embroidery, green ribbon sash, floor-length skirt",
    "lavender": "lavender princess dress, off-shoulder, short puffy sleeves, large satin bow at waist, tiered lace skirt, lilac flowers, pearls, long skirt",
    "swan": "white swan ballet dress, strapless feather bodice, knee-length layered white feather tutu skirt, silver crystals, short dress, bare legs",
    "gold": "champagne gold silk evening gown, one-shoulder, mermaid silhouette, draped fabric, art deco beading, golden sequins, long flowing train, floor-length",
    "tea": "vintage rose print tea dress, knee-length flared skirt, cream white fabric with pink rose print, short sleeves, sweetheart neckline, lace collar, green waist ribbon, bare legs",
    "coat": "camel brown long wool coat, knee-length coat, wide lapels, double-breasted, gold buttons, waist belt, long sleeves, cream white knit sweater under coat, modern winter fashion, elegant, bare legs",
    "plaid": "cream white cable knit sweater, long sleeves, red plaid pleated mini skirt, tartan, thin brown belt, modern casual winter fashion, cute, bare legs",
    "tweed": "black tweed cropped jacket, long sleeves, gold trim, pearl buttons, white ruffled blouse, matching black tweed mini skirt, modern luxury fashion, elegant, bare legs",
    "egypt": "ancient egyptian queen dress, white pleated linen sheath dress, broad gold and turquoise beaded collar necklace, golden waist belt with scarab, long lapis blue and gold front panel, slim long skirt with side slit, gold trim, elegant",
    "greek": "ancient greek goddess dress, flowing white chiton, one-shoulder draped fabric, sky blue draped sash, golden laurel leaf belt, gold shoulder brooch, soft pleats, long flowing floor-length skirt, airy",
    "angel": "angel dress, holy, pure white and pale gold dress, off-shoulder, short puffy sheer sleeves, layered white chiffon skirt with feather trim, long back train, short front hem, gold ribbon, small golden cross brooch at chest, pearls, ethereal, bare legs",
    "demon": "gothic demon queen dress, black and crimson dress, off-shoulder, black corset with red lacing, ruby gem at chest, black lace ruffles, high-low skirt with crimson red lining, long back train, short front hem, elegant, bare legs",
    "mage": "wizard robe, sorceress, deep indigo purple mage robe, wide sleeves, long sleeves, golden moon and star embroidery, short shoulder cape with gold clasp, layered long skirt, waist belt with small potion bottles, floor-length robe, magical",
    "jk": "school uniform, white collared shirt, beige cardigan, long sleeves, dark red bow tie, navy blue and grey plaid pleated skirt, knee-length skirt, neat, preppy fashion, bare legs",
    "sailor": "sailor uniform, serafuku, white long-sleeved blouse tucked into skirt, large navy blue sailor collar with white stripes, navy blue cuffs, red neckerchief, dark navy blue pleated skirt, dark blue skirt, knee-length skirt, neat, bare legs",
    "bride": "pure white wedding dress, bridal gown, off-shoulder, sheer long lace sleeves, floral lace bodice, pearl beading embroidery, layered tulle skirt with lace hem, long sweeping train spread on the floor, floor-length skirt, elegant, luxurious",
    "blackswan": "black swan ballet dress, black feather bodice, strapless, black tulle ballet tutu skirt with layered raven feathers, sparkling silver crystals on bodice, small feather epaulettes on shoulders, short dress, dramatic, elegant, bare legs",
    "mermaid": "mermaid princess gown, strapless seashell and pearl bodice, iridescent teal and blue gradient mermaid skirt, shimmering fish scale pattern, tight long skirt flaring into huge translucent fish fins at the hem, translucent fin ruffles at hips, pearl strings, aqua, sparkling",
    "kitsune": "seductive fox queen hanfu, chinese clothes, off-shoulder, crimson red to white gradient chiffon gown, translucent wide sleeves, long sleeves, layered sheer skirt fading to white, thin golden waist chain with dangling gems, gold trim, red flame embroidery, floor-length skirt, elegant",
    "moonfairy": "celestial moon goddess dress, chinese fantasy clothes, silver white to icy blue gradient layered chiffon gown, silver crescent moon waist ornament, silver embroidery, pearls, translucent long flowing ribbon shawl floating around both arms, billowing sheer blue sashes, ethereal, floor-length skirt, sparkling stardust, elegant",
    "sakura": "japanese kimono, furisode, long wide hanging sleeves, soft pink and cream white kimono with cherry blossom branch pattern, wide rose pink obi with gold cord, enormous pink bow behind waist, floral, layered white collar, floor-length kimono, elegant",
    "parfait": "sweet lolita fashion dress, pink and white frilled dress, strawberry print, short puffy sleeves, layered white lace ruffles, big pink ribbon bow on chest, bell-shaped knee-length skirt with petticoat, strawberry appliques, whipped cream frills, cute, bare legs",
    "vampire": "gothic vampire queen gown, black and dark violet dress, high lace collar open at front, long lace bell sleeves, black corset with dark ruby gems and silver chains, layered deep purple satin skirt with black lace overlay, bat wing shaped hem, floor-length skirt, elegant, luxurious",
    "forest": "forest elf fairy dress, emerald green asymmetric short dress, off-shoulder, leaf shaped petal skirt, uneven leaf hem, climbing vines and small white and pink flowers, gold leaf belt, sheer green chiffon, nature, bare legs",
    "dancer": "arabian nights royal dance costume, crimson red and gold, fitted red satin bodice covering chest and stomach, dense gold embroidery, wide ornate gold collar necklace, broad gold filigree waist belt with rows of hanging coins, fine chains and red gems, layered sheer red chiffon skirt with gold hem flowing to the floor, gold armlets, translucent red veil sleeves, sparkling metalwork, elegant",
    "idol": "idol stage costume, silver and pink, sparkling cropped jacket with star epaulettes, short sleeves, pink pleated mini skirt with silver trim, layered frills, big ribbon at waist, star brooch, holographic silver fabric, sequins, cute, bare legs",
    "rainy": "light blue floral print dress, small white flowers, knee-length flared chiffon skirt, white knit cardigan worn open over dress, long sleeves, soft wool, thin blue ribbon at neck, gentle, casual spring fashion, bare legs",
}
HAIR = {
    "raven": "very long hair, black hair, wavy hair, hime side locks, blunt bangs, flowing hair, glossy hair",
    "silver": "very long hair, silver white hair, straight hair, side-swept bangs, shiny hair, flowing hair, strands",
    "rose": "long hair, rose pink hair, voluminous curly hair, ringlets, side-swept bangs, big hair",
    "honey": "long honey blonde hair, single braid over shoulder, side braid, loose strands, curtain bangs, ribbon in braid",
    "updo": "black hair, chinese court hairstyle, hair loops, high bun, hair rings, two long side locks, parted bangs, elegant updo",
    "violet": "purple hair, violet hair, high ponytail, very long ponytail, long flowing wavy ponytail falling behind one shoulder, hair tied up high, side-swept bangs, thin sidelocks, glossy hair, shiny strands, elegant",
    "sakura": "cherry blossom pink hair, twintails, high twin tails, very long wavy twintails, airy bangs, pink hair, white satin ribbons tied at each tail, hair ribbon, glossy, soft gradient, cute",
    "sunny": "light golden blonde hair, long hair, big loose waves, voluminous wavy hair, center part, curtain bangs, hair down, soft pale gold, shiny, elegant, glamorous",
    "ice": "extremely long hair, floor-length hair, pale white to ice blue gradient hair, two-tone hair, icy blue tips, straight flowing hair, side-parted bangs, sparkling, ethereal, glossy, strands",
    "hime": "hime cut, black hair, perfectly straight long hair, blunt straight bangs, jaw-length blunt sidelocks, waist-length straight hair, sleek, glossy hair, sharp ends",
    "latte": "milk tea beige brown hair, light brown hair, single high messy bun on top of head, loose hair bun, wispy bangs, thin curly loose strands beside face, hair up, casual, soft",
    "wine": "dark wine red hair, burgundy hair, long luxurious curly hair, large glamorous curls, deep side part, one side swept over the eye, voluminous, glossy, elegant, mature",
    "bunbun": "white hair, double bun, two round hair buns on both sides of the head, pale blue ribbons on the buns, fluffy bangs, short hair, medium hair, soft wavy ends, cute",
    "ink": "black hair, high ponytail, very long perfectly straight ponytail, sleek, hair tied up high with a red ribbon, parted bangs, thin sidelocks, wuxia heroine, glossy hair, elegant",
    "mint": "mint green hair, pastel green hair, shoulder-length fluffy curly hair, bouncy ringlet curls, medium hair, airy bangs, voluminous, cute, soft",
    "frost": "silver white hair, very long thick side braid falling over one shoulder down to the waist, single long braided ponytail over chest, small blue star flowers woven into the braid, side-swept bangs, loose strands, elegant, glossy",
    "lilac": "short lilac purple hair, bob cut, airy bangs, inward curls, short hair, soft waves",
}
SHOES = {
    "glass": "transparent crystal glass high heels, sparkling glass slippers, light blue shine",
    "rose": "pink high heels, satin ribbon laced around ankles, rose decoration",
    "phoenix": "red embroidered chinese flat shoes, gold phoenix embroidery, pointed cloth shoes",
    "midnight": "dark blue high heels, ankle strap, silver star decoration, glitter",
    "gold": "gold strappy sandals, high heel sandals, leaf ornament",
    "boots": "black leather knee-high boots, long boots, high heel boots, glossy leather, slim, small gold buckle",
    "loafer": "navy blue knee-high socks, brown leather loafers, polished school shoes, neat",
    "sandal": "gold gladiator sandals, knee-high laced sandals, golden straps wrapped around calves, leaf ornament, flat sandals",
}
