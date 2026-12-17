# This file was created by: Connor Duan
# Content inspired by: Chris Bradfield
# I do solemnly swear to create concise and informative comments

'''
The game engine consists of three (four) basic components:
Input - keys, buttons, voice, mouse, touch, breath, movement, control stick
Process - input processed (direction of control, magnitude)
Output - Draw new frames pixels, sound, haptics (senses)
(Store)
change test


GOALS: survive for as long as you can
RULES: enemies chase you, can only throw weapons
FEEDBACK: visuals, sounds
FREEDOM: you can befriend enemies
'''

import pygame as pg
from os import path
from settings import *
from sprites import *
from utils import *
from random import randint, choice


# the game class a blueprint for the whole game, it does not run the game, you gotta instantiate stuff to use them
class Game:
    # when Game class is initialized, the init function makes tht specific instance become self
    def __init__(self):
        pg.init()
        pg.mixer.init()
        self.screen = pg.display.set_mode((WIDTH, HEIGHT))
        print('game class initialized')
        self.clock = pg.time.Clock()
        self.running = True
        self.playing = True
        self.score = 0
        self.highscore = 0
        self.respawn_thresh = 18
        self.respawn_growth = 0.2
        self.respawn_cooldown = 4
        self.respawn_timer = 0
        self.spawn_pts = []
        self.survival_time = 0.0
        self.best_time = 0.0
        self.agg_tp = 1
        self.mob_thresh = 9
        self.game_dir = path.dirname(__file__)
        self.img_dir = path.join(self.game_dir, 'images')
        self.spritesheet = Spritesheet(path.join(self.img_dir, "sprite_sheet.png"))
        

    def load_data(self, map):
        # self.game_dir = path.dirname(__file__)
        self.game_save_file = path.join(self.game_dir, "highscore.txt")
        # self.img_dir = path.join(self.game_dir, 'images')
        # sound handling 
        self.snd_dir = path.join(self.game_dir, 'sounds')
        self.pickup_snd = pg.mixer.Sound(path.join(self.snd_dir, "coin_pickup.mp3"))
        self.map = Map(path.join(self.game_dir, map))
        
        # sees if file exists and creates if not this is what 'x' tells with open
        try:
            with open(self.game_save_file, 'x', encoding="utf-8") as file:
                file.write("0.0")
        except FileExistsError:
            pass
            
        # Load the best survival time as a float
        with open(self.game_save_file, 'r', encoding="utf-8") as f:
            try:
                self.best_time = float(f.read().strip())
            except ValueError:
                self.best_time = 0.0
            
    def new(self):
        self.load_data('level1.txt')
        self.bg_surface = pg.Surface((WIDTH, HEIGHT))
        self.bg_surface.fill((25, 25, 35))

        # instantiates each group of sprites
        self.all_sprites = pg.sprite.Group()
        self.all_walls = pg.sprite.Group()
        self.all_mobs = pg.sprite.Group()
        self.all_bugs = pg.sprite.Group()
        self.all_coins = pg.sprite.Group()
        self.all_particles = pg.sprite.Group()
        self.all_tiles = pg.sprite.Group()
        self.all_pews = pg.sprite.Group()
        self.all_food = pg.sprite.Group()
        
        
        
        print(self.map.data)
        for row, tiles in enumerate(self.map.data):
            for col, tile in enumerate(tiles):
                if tile == '1':
                    # i added this inside the wall sprite to take and angle so the walls dont always face upward
                    
                    if col == 0:
                        angle = -90    
                    elif col == len(tiles) - 1:
                        angle = 90     
                    elif row == len(self.map.data) - 1:
                        angle = 0 
                    else:
                        angle = 0  
                    Wall(self, col, row, angle)
                if tile == 'M':
                    Mob(self, col, row, self.agg_tp)
                if tile == 'B':
                    Bug(self, col, row)
                if tile == 'C':
                    Coin(self, col, row)
                if tile == 'F':
                    Frog(self, col, row)
                if tile == '2':
                    self.spawn_pts.append((col,row))
                if tile != '':
                    bg_tile = pg.Surface((TILESIZE, TILESIZE))
                    bg_tile.fill((randint(0, 25), randint(0, 25), randint(0, 25)))
                    self.bg_surface.blit(bg_tile, (col * TILESIZE, row * TILESIZE))
                    
        for row, tiles in enumerate(self.map.data):
            for col, tile in enumerate(tiles):
                if tile == 'P':
                    self.player = Player(self, col, row)
                    if self.type == 1:
                        self.player.inventory = ["S","S","F"]
                    elif self.type == 2:
                        self.player.inventory = ["S","S","S", "S"]
                        self.player.heal = 0.5
                        self.player.dmg = 2
                        self.mob_thresh = 14
                        self.respawn_thresh = 20
                    elif self.type == 3:
                        self.player.inventory = ["F","F","F"]
                        self.player.health = 3
                        self.player.max_health = 3
                    elif self.type == 4:
                        self.player.inventory = ["S","S","S","S","F"]
                        self.player.heal = 0.5
                        self.player.dmg = 2
                        self.mob_thresh = 0
                        self.respawn_thresh = 0
                        for mob in self.all_mobs:
                            mob.kill()
        pg.mixer.music.load(path.join(self.snd_dir, "background_music.ogg"))
        pg.mixer.music.play(loops=-1)

    def run(self):
        self.playing = True
        while self.playing:
            # sets the delta time property and runs the tick function at FPS/1000
            # self.dt = self.clock.tick(FPS) / 1000
            raw_dt = self.clock.tick(FPS) / 1000.0   # or clock.tick(60) / 1000.0
            self.dt = min(raw_dt, 0.05)
            self.events() # this gets player input
            self.update() # this updates the game
            self.spawn_controller()
            self.draw() # this draws sprites
            
    
    def events(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                # write score when you quit
                if self.score > self.highscore:
                    with open(path.join(self.game_dir, self.game_save_file), 'w') as f:
                        f.write(str(self.score))
                if self.playing:
                    self.playing = False
                self.running = False
                   
    def update(self):
        self.survival_time += self.dt
        # updates all groups of sprites by calling their update function
        self.all_sprites.update()
        if self.player.dead == True:
            if self.survival_time > self.best_time:
                self.best_time = self.survival_time
                with open(self.game_save_file, 'w', encoding="utf-8") as f:
                    f.write(f"{self.best_time:.2f}")
                self.survival_time = 0.0    
            self.playing = False

    def draw_text(self, text, size, color, x, y):
        font_name = pg.font.match_font('arial')
        # instantiate the Font class
        font = pg.font.Font(font_name, size)
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        text_rect.midtop = (x,y)
        self.screen.blit(text_surface, text_rect)

    def draw(self):
        # self.screen.fill(WHITE)
        self.screen.blit(self.bg_surface, (0, 0))
        self.all_sprites.draw(self.screen)
        if not self.player.dead:
            self.player.draw_health_bar(self.screen)
            for mob in self.all_mobs:
                mob.draw_health_bar(self.screen)
        # self.draw_text("Frames per second: " + str(floor(1/self.dt) ), 24, RED, WIDTH/2, HEIGHT/4)
        
        # self.draw_text(f"HP : {self.player.health}", 15, BLCK, WIDTH/12, 25)
        # self.draw_text(f"SPEARS : {self.player.ammo}", 15, WHITE, WIDTH/12, HEIGHT/12)
        # self.draw_text(f"FOOD : {self.player.food}", 15, WHITE, WIDTH/12, HEIGHT/6)
        # self.draw_text(f"COINS : {self.player.coins}", 15, WHITE, WIDTH/12, HEIGHT/3)
        
        
        # finally understand enumerate!, it turns ("S") into (0, "S") so you can use the 0 to do more stuff
        for i, letter in enumerate(self.player.inventory):
            self.draw_text(letter, 15, WHITE, WIDTH/12 + i * 15, 50)
        
        # for mob in self.all_mobs:
        #     self.draw_text(f"AGG : {mob.agg}\nMHP : {mob.health}", 15, RED, WIDTH/12, 75)

        # self.draw_text(f"High Score:{self.highscore}", 24, WHITE, WIDTH/2, HEIGHT/11)
        # updates screen with everything drawn in back buffer flips current screen to become new back buffer
        self.draw_text(f"TIME : {self.survival_time:.2f}", 48, WHITE, WIDTH / 2, HEIGHT / 4)
        pg.display.flip()

    def show_start_screen(self):
        waiting = True
        selected = 0 
        creature_index = 0
        player_index = 0
        
        bug1_img = self.spritesheet.get_image(0,TILESIZE*7, TILESIZE,TILESIZE)
        bug2_img = self.spritesheet.get_image(TILESIZE,TILESIZE*7, TILESIZE,TILESIZE)
        mob1_img = self.spritesheet.get_image(0,TILESIZE, TILESIZE,TILESIZE)
        mob2_img = self.spritesheet.get_image(0,TILESIZE*2, TILESIZE,TILESIZE)
        mob3_img = self.spritesheet.get_image(0,TILESIZE*3, TILESIZE,TILESIZE)
        frog1_img = self.spritesheet.get_image(0,TILESIZE*4, TILESIZE,TILESIZE)
        frog2_img = self.spritesheet.get_image(TILESIZE,TILESIZE*5, TILESIZE,TILESIZE)
        frog3_img = self.spritesheet.get_image(0,TILESIZE*6, TILESIZE,TILESIZE)
        
        scv_img = self.spritesheet.get_image(0,TILESIZE, TILESIZE,TILESIZE)
        itd_img = self.spritesheet.get_image(0,TILESIZE * 11, TILESIZE,TILESIZE)
        pcf_img = self.spritesheet.get_image(0,TILESIZE * 10, TILESIZE,TILESIZE)
        player_catalog = [
            {
                "name": "SCAVENGER",
                "image": pg.transform.scale(scv_img, (40, 40)),
                "desc": "Living first-aid kit that instantly heals you\nWhy does it have legs?\nThat just makes healing you harder.",
            },
            {
                "name": "INTRUDER",
                "image": pg.transform.scale(itd_img, (40, 40)),
                "desc": "Living first-aid kit that instantly heals you\nWhy does it have legs?\nThat just makes healing you harder.",
            },
            {
                "name": "PACIFIST",
                "image": pg.transform.scale(pcf_img, (40, 40)),
                "desc": "Living first-aid kit that instantly heals you\nWhy does it have legs?\nThat just makes healing you harder.",
            }
        ]
        # prompted gemini to help me upgrade my show start screen so that i can select options and also make a list for a creature catalog
        enemies_catalog = [
            {
                "name": "ALBINO BUG",
                "image": pg.transform.scale(bug2_img, (40, 40)),
                "desc": "Living first-aid kit that instantly heals you\nWhy does it have legs?\nThat just makes healing you harder.",
            },
            {
                "name": "CAVE BUG",
                "image": pg.transform.scale(bug1_img, (40, 40)),
                "desc": "The smallest creature in the game.\nIs it really as tasty as they say it is?",
            },
            {
                "name": "PINK BEETLE",
                "image": pg.transform.scale(mob1_img, (40, 40)),
                "desc": "Not too fast, not too slow, mildy easy to tame, and mildy easy to kill.\nXOXO\nYour remarkably average predator.",
            },
            {
                "name": "PURPLE BEETLE",
                "image": pg.transform.scale(mob2_img, (40, 40)),
                "desc": "Too innocent for this pit, and way too gullible.\nTame it so it can take the hits you're too cowardly to tank.",
            },
            {
                "name": "RED BEETLE",
                "image": pg.transform.scale(mob3_img, (40, 40)),
                "desc": "This bark has bite!\nIt's a tiny ball of hatred.\nShould not be reasoned with.",
            },
            {
                "name": "CHALK GECKO",
                "image": pg.transform.scale(frog1_img, (40, 40)),
                "desc": "Camouflaging ambush predator that snaps at you when you get close enough.\n...\nThe camouflage part doesn't really work though.",
            },
            {
                "name": "HALLOWEEN GECKO",
                "image": pg.transform.scale(frog2_img, (40, 40)),
                "desc": "Evolution invested in making the CHALK GECKO a bit more tanky.\nAlso bright orange and purple.\n...\nHeading in the opposite direction of camouflage.",
            },
            {
                "name": "POPROCKS GECKO",
                "image": pg.transform.scale(frog3_img, (40, 40)),
                "desc": "Do they think standing still makes them invisible???\nEven more tanky, even more vibrant.",
            },
        ]

        # (label, color, y_position, description_text)
        options = [
            ("HEALTH", RED, HEIGHT / 2 + 60, "Pressing S or ↓ HEALS you for 1 BUG from your inventory"),
            (
                "AGGRESSION",
                RED,
                HEIGHT / 2 + 100,
                "The yellow bar above some creatures points out their aggression level.\nTreat others the way you want to be treated.",
            ),
            ("PLAY", WHITE, HEIGHT / 2 + 140, "CHOOSE YOUR CHARACTER:\nPRESS[1] SCAVENGER___________start with 2 SPEARS and 1 FOOD, spear dmg 1, 1 hp per heal\nPRESS[2] INTRUDER____________start with 4 spears, spear dmg 2, 0.5hp per heal, enemy rep is more brutal\nPRESS[3] PACIFIST____________3 health, start with 3 food, enemy rep more lenient\nPRESS[4] TEST & DEBUG\n\n   WASD or ←↑↓→\n  SPACE to shoot\n    S or ↓ to HEAL"),
            ("CREATURES", YELLOW, HEIGHT / 2 + 20, "")
        ]

        while waiting and self.running:
            self.clock.tick(FPS)

            for event in pg.event.get():
                if event.type == pg.QUIT:
                    self.running = False
                    waiting = False
                elif event.type == pg.KEYDOWN:
                    if event.key == pg.K_UP or event.key == pg.K_w:
                        selected = (selected - 1) % len(options)
                    elif event.key == pg.K_DOWN or event.key == pg.K_s:
                        selected = (selected + 1) % len(options)
                        
                    elif options[selected][0] == "CREATURES":
                        if event.key in (pg.K_LEFT, pg.K_a):
                            creature_index = (creature_index - 1) % len(enemies_catalog)
                        elif event.key in (pg.K_RIGHT, pg.K_d):
                            creature_index = (creature_index + 1) % len(enemies_catalog)
                            
                    elif options[selected][0] == "PLAYER":
                        if event.key in (pg.K_LEFT, pg.K_a):
                            player_index = (player_index - 1) % len(player_catalog)
                        elif event.key in (pg.K_RIGHT, pg.K_d):
                            player_index = (player_index + 1) % len(player_catalog)
                            
                    # elif event.key == pg.K_1 and options[selected][0] == "PLAY":
                    #     waiting = False
                    #     self.type = 1
                    #     self.agg_tp = 1
                    # elif event.key == pg.K_2 and options[selected][0] == "PLAY":
                    #     waiting = False
                    #     self.type = 2
                    #     self.agg_tp = 2
                    # elif event.key == pg.K_3 and options[selected][0] == "PLAY":
                    #     waiting = False
                    #     self.type = 3
                    #     self.agg_tp = 3
                    # elif event.key == pg.K_4 and options[selected][0] == "PLAY":
                    #     waiting = False
                    #     self.type = 4
                    #     self.agg_tp = 3

            self.screen.fill(BLCK)
            self.draw_text("SURVIVE THE PIT", 48, ORANGE, WIDTH / 2, HEIGHT / 4)
            self.draw_text(
                f"TIME SURVIVED: {self.survival_time:.1f}s",
                24,
                WHITE,
                WIDTH / 2,
                HEIGHT / 2 - 120,
            )
            
            self.draw_text(f"BEST TIME: {self.best_time:.1f}s", 24, BLUE, WIDTH / 2, HEIGHT / 2 - 80)

            if self.survival_time > 0 and self.survival_time >= self.best_time:
                self.draw_text("NEW BEST TIME!", 20, YELLOW, WIDTH / 2, HEIGHT / 2 - 80)
            for i, (text, color, y_pos, _) in enumerate(options):
                size = 24 if text != "PLAY" else 22
                self.draw_text(text, size, color, WIDTH / 2, y_pos)

                if i == selected:
                    box_rect = pg.Rect(0, 0, 280, 36)
                    box_rect.midtop = (WIDTH / 2, y_pos - 4)
                    pg.draw.rect(self.screen, WHITE, box_rect, 2)
                    
            description = options[selected][3]
            if description:
                info_rect = pg.Rect(0, 0, 440, 50)
                info_rect.midtop = (WIDTH / 2, HEIGHT / 2 + 190)
                pg.draw.rect(self.screen, BLCK, info_rect) 
                # pg.draw.rect(self.screen, WHITE, info_rect, 2)  
                self.draw_text(description, 18, WHITE, WIDTH / 2, info_rect.y + 14)
                
            info_y = HEIGHT / 2 + 215
            if options[selected][0] == "CREATURES":
                current_enemy = enemies_catalog[creature_index]
                
                # Draw left/right arrows and enemy name
                header = f"<  {current_enemy['name']} ({creature_index + 1}/{len(enemies_catalog)})  >"
                self.draw_text(header, 20, YELLOW, WIDTH / 2, info_y)
                
                # Blit the scaled 8x8 sprite centered below the name
                img_rect = current_enemy["image"].get_rect(midtop=(WIDTH / 2, info_y + 26))
                self.screen.blit(current_enemy["image"], img_rect)
                
                # Draw the enemy's traits below the sprite
                self.draw_text(current_enemy["desc"], 16, WHITE, WIDTH / 2, img_rect.bottom + 8)
                
            if options[selected][0] == "PLAY":
                current_player = player_catalog[creature_index]
                
                # Draw left/right arrows and enemy name
                header = f"<  {current_player['name']} ({player_index + 1}/{len(player_catalog)})  >"
                self.draw_text(header, 20, YELLOW, WIDTH / 2, info_y)
                
                # Blit the scaled 8x8 sprite centered below the name
                img_rect = current_player["image"].get_rect(midtop=(WIDTH / 2, info_y + 26))
                self.screen.blit(current_player["image"], img_rect)
                
                # Draw the enemy's traits below the sprite
                self.draw_text(current_player["desc"], 16, WHITE, WIDTH / 2, img_rect.bottom + 8)
            # else:
            #     description = options[selected][3]
            #     if description:
            #         self.draw_text(description, 18, WHITE, WIDTH / 2, info_y + 10)

            pg.display.flip()
        
    def spawn_controller(self):
        
        population = len(self.all_mobs) + len(self.all_bugs)
        
        self.respawn_thresh += self.respawn_growth * (self.dt / 1000)
            
        if population < self.respawn_thresh:
            self.respawn_timer += self.dt
            if self.respawn_timer > self.respawn_cooldown:
                self.respawn_timer = 0
                
                safe_len = 4 * TILESIZE
                safe_spawns = []
                for col, row in self.spawn_pts:
                    spawn_pos = vec(col * TILESIZE, row * TILESIZE)
                    if (spawn_pos - self.player.pos).length() > safe_len:
                        safe_spawns.append((col,row))
                
                batch = randint(1,2)

                
                for _ in range(batch):
                    spot = choice(safe_spawns)
                    col, row = spot
                    roll = randint(1, 100)  
                    if roll < 70:         
                        Bug(self, col, row)
                    elif roll <= 100 and len(self.all_mobs) < self.mob_thresh:
                        Mob(self, col, row, self.agg_tp)
                    else:
                        Bug(self,col,row)
        
            
            
        
        
        
if __name__ == "__main__":
    g = Game()

while g.running:
    g.show_start_screen()
    g.new()
    g.run()

pg.quit()