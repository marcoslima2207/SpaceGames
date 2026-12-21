import type { GameplayAlbum } from './gameplay-catalog';

// A null entry uses the game's store page as its source.
const galleries: [string, string, string, (string | null)[]][] = [
  ["BLACK","pc-60605","https://www.gamersyde.com/game_black_605_en.html",["https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html","https://www.gamersyde.com/news_black_images_and_artworks-2520_en.html"]],
  ["Freddy Fazbear's Pizzeria Simulator","pc-738060","https://store.steampowered.com/app/738060/",[null,null,"https://apps.apple.com/us/app/id1455781522","https://apps.apple.com/us/app/id1455781522","https://apps.apple.com/us/app/id1455781522","https://apps.apple.com/us/app/id1455781522","https://apps.apple.com/us/app/id1455781522","https://apps.apple.com/us/app/id1455781522","https://apps.apple.com/us/app/id1455781522","https://apps.apple.com/us/app/id1455781522"]],
  ["Ultimate Custom Night","pc-871720","https://store.steampowered.com/app/871720/",[null,null,null,null,null,null,null,null,null,null]],
  ["Monster High: New Ghoul in School","pc-396400","https://www.familyfriendlygaming.com/Images/2015/Monster%20High%20New%20Ghoul%20In%20School.html",[null,null,null,null,null,null,null,null,null,null]],
  ["Five Nights at Freddy's 2","pc-332800","https://store.steampowered.com/app/332800/",["https://apps.apple.com/us/app/five-nights-at-freddys-2/id941143328",null,"https://apps.apple.com/us/app/five-nights-at-freddys-2/id941143328","https://apps.apple.com/us/app/five-nights-at-freddys-2/id941143328",null,"https://apps.apple.com/us/app/five-nights-at-freddys-2/id941143328","https://apps.apple.com/us/app/five-nights-at-freddys-2/id941143328",null,"https://apps.apple.com/us/app/five-nights-at-freddys-2/id941143328",null]],
  ["Five Nights at Freddy's 3","pc-354140","https://store.steampowered.com/app/354140/",[null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=429838349","https://steamcommunity.com/sharedfiles/filedetails/?id=3647221270","https://steamcommunity.com/sharedfiles/filedetails/?id=3468122534","https://steamcommunity.com/sharedfiles/filedetails/?id=3348628657","https://steamcommunity.com/sharedfiles/filedetails/?id=3546847007"]],
  ["Five Nights at Freddy's 4","pc-388090","https://store.steampowered.com/app/388090/",["https://apps.apple.com/us/app/five-nights-at-freddys-4/id1023146677","https://apps.apple.com/us/app/five-nights-at-freddys-4/id1023146677",null,"https://apps.apple.com/us/app/five-nights-at-freddys-4/id1023146677","https://apps.apple.com/us/app/five-nights-at-freddys-4/id1023146677",null,"https://apps.apple.com/us/app/five-nights-at-freddys-4/id1023146677","https://apps.apple.com/us/app/five-nights-at-freddys-4/id1023146677",null,"trailer"]],
  ["Killing Floor","pc-1250","https://store.steampowered.com/app/1250/",[null,null,null,null,null,null,null,null,null,null]],
  ["BioShock","pc-7670","https://store.steampowered.com/app/7670/",[null,null,null,null,null,null,null,null,null]],
  ["Fallout 2","pc-38410","https://store.steampowered.com/app/38410/",[null,null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=3858101841","https://steamcommunity.com/sharedfiles/filedetails/?id=3857166071","https://steamcommunity.com/sharedfiles/filedetails/?id=3856732645","https://steamcommunity.com/sharedfiles/filedetails/?id=3850851256"]],
  ["Five Nights at Freddy's: Sister Location","pc-506610","https://store.steampowered.com/app/506610/",[null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=787560457","https://steamcommunity.com/sharedfiles/filedetails/?id=2510796734","https://steamcommunity.com/sharedfiles/filedetails/?id=2063748096","https://steamcommunity.com/sharedfiles/filedetails/?id=777292519","https://steamcommunity.com/sharedfiles/filedetails/?id=776505541"]],
  ["Dragon Ball Z: Budokai Tenkaichi 3","wii-budokai-tenkaichi-3","https://gamesdb.launchbox-app.com/games/images/7303-dragon-ball-z-budokai-tenkaichi-3",["https://www.gamersyde.com/news_images_dbz_budokai_tenkaichi_3-5231_en.html","https://www.gamersyde.com/news_images_dbz_budokai_tenkaichi_3-5231_en.html","https://www.gamersyde.com/news_images_dbz_budokai_tenkaichi_3-5231_en.html","https://www.gamersyde.com/news_images_dbz_budokai_tenkaichi_3-5231_en.html","https://www.gamersyde.com/news_images_dbz_budokai_tenkaichi_3-5231_en.html","https://www.gamersyde.com/news_images_dbz_budokai_tenkaichi_3-5231_en.html","https://www.gamersyde.com/news_images_of_dbz_budokai_tenkaichi_3-5506_en.html","https://www.gamersyde.com/news_images_of_dbz_budokai_tenkaichi_3-5506_en.html","https://www.gamersyde.com/news_images_of_dbz_budokai_tenkaichi_3-5506_en.html","https://www.gamersyde.com/news_images_of_dbz_budokai_tenkaichi_3-5506_en.html"]],
  ["Goat Simulator","pc-265930","https://store.steampowered.com/app/265930/",[null,null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=3608132004","https://steamcommunity.com/sharedfiles/filedetails/?id=3401257351","https://steamcommunity.com/sharedfiles/filedetails/?id=3316131691","https://steamcommunity.com/sharedfiles/filedetails/?id=3407494005"]],
  ["Don't Starve","pc-219740","https://store.steampowered.com/app/219740/",[null,null,null,null,null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=1742738992"]],
  ["Hollow Knight","pc-367520","https://store.steampowered.com/app/367520/",[null,null,null,null,null,null,null,null,null,null]],
  ["Ultimate Marvel vs. Capcom 3","pc-357190","https://store.steampowered.com/app/357190/",[null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=3449887850","https://steamcommunity.com/sharedfiles/filedetails/?id=3389244829","https://steamcommunity.com/sharedfiles/filedetails/?id=3593502192","https://steamcommunity.com/sharedfiles/filedetails/?id=2742168977","https://steamcommunity.com/sharedfiles/filedetails/?id=3470533129"]],
  ["Resident Evil 4","pc-254700","https://store.steampowered.com/app/254700/",[null,null,null,null,null,null,null,null,null,null]],
  ["Mortal Kombat 9","pc-237110","https://store.steampowered.com/app/237110/",[null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=3522686122","https://steamcommunity.com/sharedfiles/filedetails/?id=3558211244","https://steamcommunity.com/sharedfiles/filedetails/?id=3495528568","https://steamcommunity.com/sharedfiles/filedetails/?id=3668201483","https://steamcommunity.com/sharedfiles/filedetails/?id=3677945949"]],
  ["Five Nights at Freddy's","pc-319510","https://store.steampowered.com/app/319510/",[null,null,null,null,null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=3860055007"]],
  ["Rayman Origins","pc-207490","https://store.steampowered.com/app/207490/",[null,null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=3860039260","https://steamcommunity.com/sharedfiles/filedetails/?id=3859146073","https://steamcommunity.com/sharedfiles/filedetails/?id=3857828097"]],
  ["DOOM II","pc-2300","https://store.steampowered.com/app/2300/",[null,null,null,null,null,"https://steamcommunity.com/sharedfiles/filedetails/?id=3477380230","https://steamcommunity.com/sharedfiles/filedetails/?id=3586855256","https://steamcommunity.com/sharedfiles/filedetails/?id=3479037061","https://steamcommunity.com/sharedfiles/filedetails/?id=3376613363","https://steamcommunity.com/sharedfiles/filedetails/?id=3362193704"]],
  ["DOOM","pc-2280","https://store.steampowered.com/app/2280/",[null,null,null,null,null,null,null,null,null]],
  ["Cuphead","pc-268910","https://store.steampowered.com/app/268910/",[null,null,null,null,null,null,null,null,null,null]],
];

export const driveAlbums: ReadonlyMap<string, GameplayAlbum> = new Map(
  galleries.map(([title, folder, source, sources]) => [
    title.toLocaleLowerCase('pt-BR'),
    {
      folder, source, cover: 'cover.webp', coverSource: source,
      screenshots: sources.map((page, index) => {
        const officialGallery = folder === 'pc-332800' || folder === 'pc-388090';
        const prefix = page === 'trailer' ? 'bedroom-' : officialGallery ? 'official-' : '';
        const number = prefix + String(index + 1).padStart(2, '0');
        return {
          file: number + '.webp', thumbnail: number + '-thumb.webp',
          alt: `Gameplay de ${title}, captura ${index + 1}`, source: page === 'trailer' ? source : page ?? source
        };
      })
    }
  ])
);
