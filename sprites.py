import pygame as pg
from pygame.sprite import Sprite
from settings import *
from utils import *
from os import path
from random import uniform, randint, choice
from itertools import chain

vec = pg.math.Vector2
color = pg.Color

# asked gemini to help me write the math for a lerp function that can find a number step toward another
def larp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

# create player class with Sprite as super Class

def collide_hit_rect(one, two):
    return one.hit_rect.colliderect(two.rect)

# this function checks for x and y collision in sequence and sets the position based on collision direction

def collide_with_stuff(sprite, group, dir):
    if dir == 'x':
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # print("collided with wall from x dir")
            if hits[0].rect.centerx > sprite.hit_rect.centerx:
                sprite.pos.x = hits[0].rect.left - sprite.hit_rect.width / 2
            if hits[0].rect.centerx < sprite.hit_rect.centerx:
                sprite.pos.x = hits[0].rect.right + sprite.hit_rect.width / 2
            sprite.vel.x = 0
            sprite.hit_rect.centerx = sprite.pos.x
    if dir == 'y':
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # print("collided with wall from y dir")
            if hits[0].rect.centery > sprite.hit_rect.centery:
                sprite.pos.y = hits[0].rect.top - sprite.hit_rect.height / 2
            if hits[0].rect.centery < sprite.hit_rect.centery:
                sprite.pos.y = hits[0].rect.bottom + sprite.hit_rect.height / 2
            sprite.vel.y = 0
            sprite.hit_rect.centery = sprite.pos.y

class Player(Sprite):
    def __init__(self, game, x, y, type):
        self.facing_right = True
        self.groups = game.all_sprites
        # also __init__ superclass so Player class has features of superclass
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        # self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        
        # player motion attributes
        self.vel = vec(0,0)
        self.acc = vec(0,0)
        self.pos = vec(x,y) * TILESIZE
        self.cofric = PLAYER_FRIC
        self.hit_rect = PLAYER_HIT_RECT
        
        self.current_frame = 0
        self.last_update = 0
        self.jumping = False
        self.moving = False
        
        # these ones handle gameplay mechanics
        self.health = 5
        self.max_health = 5
        self.inv = False
        self.inv_timer = 0
        self.inv_duration = 60
        self.coins = 0
        self.type = type
        self.inventory = []
        self.heal = 1
        self.dead = False
        self.dmg = 1
        self.threw = 0
        self.space_held = False
        self.down_held = False
        # print("player instance created")
        self.load_images()
        
    def get_keys(self):
        keys = pg.key.get_pressed()
        # asked gemini if there was a way to count holding down as 1 press and not 1 press every frame
        keys2 = pg.key.get_just_pressed()
        # not using keys2 anymore, turn out it interferes with the event method in main game class
        if keys[pg.K_LEFT] or keys[pg.K_a]:
            self.acc.x = -PLAYER_ACC
            self.facing_right = False
        if keys[pg.K_RIGHT] or keys[pg.K_d]:
            self.acc.x = PLAYER_ACC
            self.facing_right = True
        
        # else:
        #     self.vel.x *= 0.8
            
        if keys[pg.K_UP] and self.jumping == False:
            self.vel.y = -PLAYER_JUMP_ACC
            self.jumping = True
            
        if keys[pg.K_w] and self.jumping == False:
            self.vel.y = -PLAYER_JUMP_ACC
            self.jumping = True
            
        # throwing
        if keys[pg.K_SPACE]:
            if not self.space_held:
                self.space_held = True
                if self.inventory != [] and self.inventory[-1] == "S":
                        shoot_dir = randint(10, 12)
                        shoot_right = True
                        if self.facing_right == False:
                            shoot_dir = randint(-12,-10)
                            shoot_right = False
                        PewPew(self.game, self.hit_rect.centerx, self.hit_rect.centery, TILESIZE / 4, TILESIZE / 4, vec(shoot_dir, -2), shoot_right, self.dmg)
                        self.inventory.remove("S")
                        self.threw = pg.time.get_ticks()
                elif self.inventory != [] and self.inventory[-1] == "F":
                        shoot_dir = 5
                        shoot_right = True
                        if self.facing_right == False:
                            shoot_dir = -5
                            shoot_right = False
                        Food(self.game, self.hit_rect.centerx, self.hit_rect.centery, TILESIZE / 4, TILESIZE / 4, vec(shoot_dir, -2), shoot_right)
                        self.inventory.remove("F")
                        self.threw = pg.time.get_ticks()
                
        else:
            self.space_held = False
            
        
        # wrote this to prevent throwing and then immediately picking up
        
        now = pg.time.get_ticks()    
        if now - 500 >= self.threw:
            pew = pg.sprite.spritecollide(self, self.game.all_pews, False)
            food = pg.sprite.spritecollide(self, self.game.all_food, False)
            bug = pg.sprite.spritecollide(self, self.game.all_bugs, False)
            
            if pew:
                pew[0].kill()
                self.inventory.append("S")
                self.game.pickup_snd.play()
                
            elif food:
                food[0].kill()
                self.inventory.append("F")
                self.game.pickup_snd.play()
                print("bug")
                
            elif bug:
                if bug[0].type == 2:
                    heal = self.max_health - self.health
                    self.health += heal
                    bug[0].kill()
                else:
                    bug[0].kill()
                    self.inventory.append("F")
                self.game.pickup_snd.play()
            
            self.threw = 0
            
        if keys[pg.K_DOWN]:
            if not self.down_held:
                self.down_held = True
                if "F" in self.inventory and self.health < self.max_health:
                    self.inventory.remove("F")
                    self.health += self.heal
        
        else:
            self.down_held = False
            
    
    # seperated heal into small method so picking up stuff wont also immediately heal you            
    # def use_heal(self):
    #     if "F" in self.inventory and self.health < self.max_health:
    #         self.inventory.remove("F")
    #         self.health += self.heal
        
    # uses the type to pick image for player  
    def load_images(self):
        if self.type == 1:
            self.idle_frames = [self.spritesheet.get_image(0,0, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,0, TILESIZE,TILESIZE)]
        if self.type == 2:
            self.idle_frames = [self.spritesheet.get_image(0,TILESIZE * 11, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,TILESIZE * 11, TILESIZE,TILESIZE)]
        if self.type == 3:
            self.idle_frames = [self.spritesheet.get_image(0,TILESIZE * 10, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,TILESIZE * 10, TILESIZE,TILESIZE)]
        
    def animate(self):
        now = pg.time.get_ticks()
        if not self.jumping and not self.moving:
            # this determines when to update the screen
            self.image = self.idle_frames[self.current_frame]
            if self.facing_right == False:
                self.image = pg.transform.flip(self.image, True, False)
            
            if now - self.last_update > 350:
                self.last_update = now
                self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
                bottom = self.rect.bottom
                self.rect.bottom = bottom
                
            self.rect = self.image.get_rect()
            '''
            elif self.moving:
                if now - self.last_update > 350:
                    self.last_update = now
                    self.current_frame = (self.current_frame + 1) % len(self.moving_frames)
                    bottom = self.rect.bottom
                    self.image = self.moving_frames[self.current_frame]
                    self.rect = self.image.get_rect()
                    self.rect.bottom = bottom
            elif self.jumping:
                if now - self.last_update > 350:
                    self.last_update = now
                    self.current_frame = (self.current_frame + 1) % len(self.jumping_frames)
                    bottom = self.rect.bottom
                    self.image = self.jumping_frames[self.current_frame]
                    self.rect = self.image.get_rect()
                    self.rect.bottom = bottom
            '''
            
    def check_health(self):

        # basically if you wanna have different types of enemies
        # you can take the enemies and put them in a list and find the damage taken from each enemy
        
        
        enemy_groups = [
            (self.game.all_mobs, 2),
            # (self.game.all_mob2, 4)
        ]

        if self.inv == False:
            for group, dmg in enemy_groups:
                hits = pg.sprite.spritecollide(self, group, False)
                for mob in hits:
                    if mob.att == True:
                        self.health -= dmg * len(hits)
                        self.inv = True
                        self.inv_timer = self.inv_duration
                        break
                
        if self.inv == True:
            self.inv_timer -= 1
            if self.inv_timer <= 0:
                self.inv = False

    # draws health bar
    def draw_health_bar(self, surf):
        if self.health < 0:
            self.health = 0
        BAR_LENGTH = TILESIZE
        BAR_HEIGHT = 4
        fill = (self.health / 5) * BAR_LENGTH
    
        outline_rect = pg.Rect(self.pos.x - BAR_LENGTH // 2, self.pos.y - TILESIZE, BAR_LENGTH, BAR_HEIGHT)
        fill_rect = pg.Rect(self.pos.x - BAR_LENGTH // 2, self.pos.y - TILESIZE, fill, BAR_HEIGHT)
        
        pg.draw.rect(surf, RED, fill_rect)
        # pg.draw.rect(surf, WHITE, outline_rect, 2)
            
    def update(self):
        
        
        # this is all motion handling
        dt = self.game.dt
        
        self.acc = vec(0,0.4)
        self.get_keys()
        self.animate()
        
        self.acc.x += self.vel.x * self.cofric
        self.vel.x += self.acc.x
        self.vel.y += self.acc.y

        if abs(self.vel.x) < 0.2:
            self.vel.x = 0

        self.pos.x += self.vel.x + 0.5 * self.acc.x
        self.pos.y += self.vel.y + 0.5 * self.acc.y
        
        self.rect.center = self.pos
    
        # self.pos.x += self.vel.x + 0.5 * self.acc.x
        # self.pos.y += self.vel.y + 0.5 * self.acc.y * self.game.dt
            
        hits = pg.sprite.spritecollide(self, self.game.all_coins, True)
        if hits:
            self.coins += 1
            self.game.score += 1
            self.game.pickup_snd.play()
            # print(f"I have {self.coins} coins")
            for i in range(20):
                Particle(self.game, hits[0].rect.x, hits[0].rect.y, 1, GOLD)
                hits[0].kill()
            # print(str(len(self.game.all_particles)))

        self.hit_rect.centerx = self.pos.x
        collide_with_stuff(self, self.game.all_walls, 'x')
        self.hit_rect.centery = self.pos.y
        collide_with_stuff(self, self.game.all_walls, 'y')
        self.rect.center = self.hit_rect.center

        self.pos = vec(self.hit_rect.center)
        self.rect.center = self.hit_rect.center

        foot_rect = pg.Rect(self.hit_rect.left + 2, self.hit_rect.bottom, self.hit_rect.width - 4, 2)
        floor_hits = [w for w in self.game.all_walls if foot_rect.colliderect(w.rect)]

        if floor_hits:
            self.jumping = False
        elif not floor_hits:
            self.jumping = True
        
        # print("pos:", self.pos, "hit_rect:", self.hit_rect.center, "rect:", self.rect.center, "hp:", self.health)
        self.check_health()
        if self.health <= 0:
            self.dead = True
            self.kill()
        
        # self.draw_health_bar(self.game.screen)
           
class PewPew(Sprite):
    # this is the spear
    def __init__(self, game, x, y, w, h, pew_vel, right, dmg):
        self.groups = game.all_sprites, game.all_pews
        Sprite.__init__(self, self.groups)
        self.game = game
        
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        
        spear_height = int(TILESIZE * 0.75)
        # spear_y_offset = TILESIZE + int(TILESIZE * 2)
        self.image = self.spritesheet.get_image(0, TILESIZE * 4, TILESIZE, spear_height)
        self.image.set_colorkey(BLACK)


        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y - TILESIZE / 2
        
        # so the spear doesnt always face left
        self.facing_right = right
        self.vel_x = pew_vel.x
        self.vel_y = pew_vel.y
        self.dmg = dmg
        self.stuck = False
        self.thrown = False
        self.wall_hit_happened = False
        self.mob_hit_happened = False
        self.active = False

    def update(self):
        # my update function determines the state of the spear, and then runs states to determine what to do,
        # so states actually doesn't know what state the spear is in
        wall_hits = pg.sprite.spritecollide(self, self.game.all_walls, False)
        if wall_hits and self.wall_hit_happened == False:
            self.wall_hit_happened = True
            for i in range(randint(2, 4)):
                Particle(self.game, self.rect.x, self.rect.y, 0.5, BLCK)
                
            self.stuck = True
            self.thrown = False
        
        elif wall_hits and self.wall_hit_happened == True:
            self.stuck = True
            self.thrown = False
            
        else:
            self.wall_hit_happened = False

        mob_hits = pg.sprite.spritecollide(self, self.game.all_mobs, False)
        if mob_hits and self.mob_hit_happened == False:
            self.mob_hit_happened = True
            for i in range(randint(2, 4)):
                Particle(self.game, self.rect.x, self.rect.y, 0.5, RED)
                
            self.stuck = True
            self.thrown = False
        
        elif mob_hits and self.mob_hit_happened == True:
            self.stuck = True
            self.thrown = False
        
        else:
            self.mob_hit_happened = False
        
        if not wall_hits and not mob_hits:
            self.stuck = False
            self.thrown = True
            
    

        self.states()
        self.vel_x += self.acc.x * self.game.dt
        self.vel_y += self.acc.y * self.game.dt
        
        self.rect.x += self.vel_x 
        self.rect.y += self.vel_y
        
    def states(self):
        self.active = False
        # stays stuck if hit wall and plays second sprite
        if self.stuck == True:
            self.acc = vec(0,0)
            self.vel_x = 0
            self.vel_y = 0
            self.image = self.spritesheet.get_image(TILESIZE, TILESIZE * 8, TILESIZE, TILESIZE)
            if self.facing_right == False:
                self.image = pg.transform.flip(self.image, True, False)
            self.image.set_colorkey(BLACK)
            
        # if thrown then moves
        if self.thrown == True:
            self.active = True
            self.acc = vec(0,10)
            self.image = self.spritesheet.get_image(0, TILESIZE * 8, TILESIZE, TILESIZE)
            if self.facing_right == False:
                self.image = pg.transform.flip(self.image, True, False)
            self.image.set_colorkey(BLACK)
                    
class Food(Sprite):
    def __init__(self, game, x, y, w, h, pew_vel, right):
        self.groups = game.all_sprites, game.all_food
        Sprite.__init__(self, self.groups)
        self.game = game
        
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        food_height = int(TILESIZE * 0.75)      
        self.image = self.spritesheet.get_image(0, TILESIZE * 9, TILESIZE, food_height)
        self.image.set_colorkey(BLACK)


        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y - TILESIZE / 2
        
        self.facing_right = right
        self.vel_x = pew_vel.x
        self.vel_y = pew_vel.y
        self.stuck = False
        self.thrown = False
        self.wall_hit_happened = False
        self.mob_hit_happened = False

    def update(self):
        
        wall_hits = pg.sprite.spritecollide(self, self.game.all_walls, False)
        if wall_hits and self.wall_hit_happened == False:
            self.wall_hit_happened = True
            for i in range(randint(2, 4)):
                Particle(self.game, self.rect.x, self.rect.y, 0.5, BLCK)
                
            self.stuck = True
            self.thrown = False
        
        elif wall_hits and self.wall_hit_happened == True:
            self.stuck = True
            self.thrown = False
            
        else:
            self.wall_hit_happened = False

        mob_hits = pg.sprite.spritecollide(self, self.game.all_mobs, False)
        if mob_hits and self.mob_hit_happened == False:
            self.mob_hit_happened = True
            for i in range(randint(2, 4)):
                Particle(self.game, self.rect.x, self.rect.y, 0.5, RED)
                
            self.stuck = True
            self.thrown = False
        
        elif mob_hits and self.mob_hit_happened == True:
            self.stuck = True
            self.thrown = False
        
        else:
            self.mob_hit_happened = False
        
        if not wall_hits and not mob_hits:
            self.stuck = False
            self.thrown = True
            
    

        self.states()
        self.vel_x += self.acc.x * self.game.dt
        self.vel_y += self.acc.y * self.game.dt
        
        self.rect.x += self.vel_x
        self.rect.y += self.vel_y
        
    def states(self):
        if self.stuck == True:
            self.acc = vec(0,0)
            self.vel_x = 0
            self.vel_y = 0
            self.image = self.spritesheet.get_image(0, TILESIZE * 9, TILESIZE, TILESIZE)
            if self.facing_right == False:
                self.image = pg.transform.flip(self.image, True, False)
            self.image.set_colorkey(BLACK)
            
        if self.thrown == True:
            self.acc = vec(7,20)
            self.image = self.spritesheet.get_image(0, TILESIZE * 9, TILESIZE, TILESIZE)
            if self.facing_right == False:
                self.image = pg.transform.flip(self.image, True, False)
            self.image.set_colorkey(BLACK)
                        
class Frog(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_mobs
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.image = self.spritesheet.get_image(0,TILESIZE * 2,TILESIZE, TILESIZE)
        # self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.speed = 80
        self.base_speed = 80
        self.vel = vec(0,0)
        self.pos = vec(x,y) * TILESIZE
        self.hit_rect = MOB_HIT_RECT.copy()
        self.current_frame = 0
        self.last_update = 0
        self.type = randint(1,100)
        if self.type <= 35:
            self.health = 3
            
        elif self.type <= 80:
            self.health = 5
            
        elif self.type <= 100:
            self.health = randint(5,7)
            
        # handles aggressiveness
        self.agg = randint(1,6)
        self.att = True
        self.inv = False
        self.hit_time = 0
        self.lunge_range = TILESIZE * 5
        self.lunge_speed = 4
        self.lunge_dur = 250
        self.lunge_cooldown = 1300
        self.lunge_timer = 0
        self.last_lunge = -1300
        self.lunging = False
        self.lunge_dir = vec(0, 0)
        loyal = randint(0,1)
        if loyal == 0:
            self.stay_loyal = True
        
        else:
            self.stay_loyal = False
        self.last_bite = 0
        self.bite_duration = 250
        self.struck_happened = False
        self.facing_right = True
        self.load_images()
        # self.current_color = pg.Color(119, 128, 136)
        # # self.camo = (0,0,0)
        # self.caming = False
        # base_frame = self.image.copy().convert_alpha()
        # # w, h = base_frame.get_size()
        # # for px in range(w):
        # #     for py in range(h):
        # #         c = base_frame.get_at((px, py))
        # #         if (c.r, c.g, c.b) == (255, 255, 0):
        # #             base_frame.set_at((px, py), (0, 0, 0, 0))
        
    def load_images(self):
        # three dif types of frogs
        if self.type <= 35:
            self.idle_frames = [self.spritesheet.get_image(0,TILESIZE * 4, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,TILESIZE * 4, TILESIZE,TILESIZE)]
        elif self.type <= 80:
            self.idle_frames = [self.spritesheet.get_image(0,TILESIZE * 5, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,TILESIZE * 5, TILESIZE,TILESIZE)]
        elif self.type <= 100:
            self.idle_frames = [self.spritesheet.get_image(0,TILESIZE * 6, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,TILESIZE * 6, TILESIZE,TILESIZE)]
                
                
    def animate(self):
            now = pg.time.get_ticks()
            # bottom = self.rect.bottom
            self.image = self.idle_frames[self.current_frame]
            # self.rect = self.image.get_rect()
            # self.rect.bottom = bottom
                
            bite_hit = pg.sprite.collide_rect(self, self.game.player)
            if bite_hit:
                self.current_frame = 1
                self.last_bite = now
                
            if self.current_frame == 1 and now - self.last_bite > self.bite_duration:
                self.current_frame = 0
                
            if self.facing_right == False:
                self.image = pg.transform.flip(self.image, True, False)
                
            '''
            long chunk of failed attempts at letting enemy camouflage
            really wanted to do this
            '''
            # base_frame = self.image.copy()
            # base_frame.set_colorkey((255, 255, 0))
            
            # if self.vel == (0,0):
            #     self.caming = True 
                
                
            # elif self.vel != (0,0):
            #     self.caming = False
                
            # bg = self.game.bg_surface
            # x = round(self.pos.x)
            # y = round(self.pos.y)
            
            # color = bg.get_at((x, y))
            # # rgb = (color.r, color.g, color.b)
            
            # # gemini helped me write this line to prevent a bug
            # t = min(10.0, 30.0 * self.game.dt)
            
            # # r_camo = color.r - self.current_color.r
            # # g_camo = color.g - self.current_color.g
            # # b_camo = color.b - self.current_color.b
            
            # r_change = round(lerp(self.current_color.r, color.r, t))
            # g_change = round(lerp(self.current_color.g, color.g, t))
            # b_change = round(lerp(self.current_color.b, color.b, t))
            
            # if self.caming == True:
            #     self.current_color.r = r_change
            #     self.current_color.g = g_change
            #     self.current_color.b = b_change
            #     self.caming = False
                
            # tint_layer = pg.Surface(base_frame.get_size(), pg.SRCALPHA)
            # tint_layer.fill((self.current_color.r, self.current_color.g, self.current_color.b, 255))
            # base_frame.blit(tint_layer, (0, 0), special_flags=pg.BLEND_RGBA_MULT)
            # self.image = base_frame
            
            
            

            # gb = int(max(0, min(200, ((5 - self.agg) / 7) * 255)))
            # new_color = (255, gb, gb)

            # pixels = pg.PixelArray(self.image)
            # pixels.replace(self.current_color, new_color, distance = 0.25)
            # pixels.close()
            
            # self.current_color = new_color
                
            
            # if self.struck_happened == True:
            #     # pixelarray can change all pixels of one color to another in an image
            #     pixels = pg.PixelArray(self.image)
            #     # the formula is pixels.replace(old rgb, new rgb)
            #     pixels.replace(RED, BLCK)
            #     pixels.close()
                    
    def sight(self, obj):
        my_pos = vec(self.rect.center)
        obj_pos = vec(obj.rect.center)
        sight_line = obj_pos - my_pos
        dist = sight_line.length()
        self.last_seen = vec(0,0)

        if sight_line == (0,0):
            return True
        
        # Gemini helped me write this to optimize for better fps, is obj is too far automatically return false
        max_sight_sq = (TILESIZE * 5) ** 2
        if (vec(obj.rect.center) - vec(self.rect.center)).length_squared() > max_sight_sq:
            return False
        
        # normalizing stuff gives the simplest version of a vector the direction only
        sight_dir = sight_line.normalize()
        check_rect = pg.Rect(0, 0, 4, 4)
        
        obj_dist = 0
        
        
        while obj_dist < dist:
            current_pos = my_pos + sight_dir * obj_dist
            check_rect.center = (current_pos.x, current_pos.y)
            for wall in self.game.all_walls:
                if check_rect.colliderect(wall.rect):
                    self.last_seen = current_pos - (sight_dir * 4)
                    return False

            obj_dist += 4

        return True       
    
    def draw_health_bar(self, surf):
        if self.health < 0:
            self.health = 0
        BAR_LENGTH = TILESIZE
        BAR_HEIGHT = 4
        fill = (self.health / 5) * BAR_LENGTH
    
        outline_rect = pg.Rect(self.pos.x - BAR_LENGTH // 2, self.pos.y - TILESIZE, BAR_LENGTH, BAR_HEIGHT)
        fill_rect = pg.Rect(self.pos.x - BAR_LENGTH // 2, self.pos.y - TILESIZE, fill, BAR_HEIGHT)
        
        pg.draw.rect(surf, RED, fill_rect)
        # pg.draw.rect(surf, WHITE, outline_rect, 2) 
    
    # the behave function in all classes is the most important, it handles where to move, how to calculate reputation adn sight and follow vectors
    def behave(self, obj):
        now = pg.time.get_ticks()
        food = pg.sprite.spritecollide(self, self.game.all_food, True)
        if food:
            self.agg -= 1

        pew_hits = pg.sprite.spritecollide(self, self.game.all_pews, False)
        for pew in pew_hits:
            if pew.active == True and self.agg > 0:
                self.agg += 2
            elif pew.active == True and self.agg <= 0 and self.stay_loyal == False:
                self.agg += 1
                
        if self.agg <= 0:
            self.att = False
            other_mobs = (mob for mob in self.game.all_mobs if mob is not self)
            candidates = chain(self.game.all_bugs, self.game.all_food, other_mobs, [self.game.player])
            seen_target = next((target for target in candidates if self.sight(target)), None)
            if seen_target:
                self.follow(seen_target)
            else:
                self.vel = vec(0, 0)
            return

        self.att = True
        if self.lunging:
            if now - self.lunge_timer < self.lunge_dur:
                self.vel = self.lunge_dir * self.lunge_speed
                return
            else:
                self.lunging = False
                self.last_lunge = now
                self.vel = vec(0, 0)
                return
            
        other_mobs = (mob for mob in self.game.all_mobs if mob is not self)
        candidates = chain([self.game.player], self.game.all_bugs, self.game.all_food, other_mobs)

        seen_target = next(
            (target for target in candidates if self.sight(target)),
            None,
        )
        
        if seen_target is None:
            self.vel = vec(0, 0)
            return

        dist = (vec(seen_target.rect.center) - vec(self.rect.center)).length()
        if dist <= self.lunge_range and self.sight(seen_target) and now - self.last_lunge >= self.lunge_cooldown:
            self.lunge(seen_target)
        else:
            self.vel = vec(0, 0)
            
    def follow(self, obj):
        direction = vec(obj.rect.centerx - self.rect.centerx, obj.rect.centery - self.rect.centery)
        if direction.length() > 0:
            direction = direction.normalize()
        self.vel = direction
            
    # the frog only lunges when you get close
    def lunge(self, obj):
        now = pg.time.get_ticks()
        direction = vec(obj.rect.centerx - self.rect.centerx, obj.rect.centery - self.rect.centery)

        if direction.length() > 0:
            self.lunge_dir = direction.normalize()
        else:
            self.lunge_dir = vec(0, 0)
            return

        self.lunging = True
        self.lunge_timer = now
        self.vel = self.lunge_dir * self.lunge_speed
        
        
    
    def update(self):
        if self.agg > 0:
            self.speed = self.base_speed + self.agg * 5
        if self.vel.x < 0:
            self.facing_right = False
            
        elif self.vel.x == 0:
            self.instantiated = choice([True, False])
        
        else:
            self.facing_right = True
            
        self.animate()
        
        # self.follow(self.game.player)
        self.behave(self.game.player)
        self.pos += self.vel * self.speed * self.game.dt
        self.hit_rect.centerx = self.pos.x
        collide_with_stuff(self, self.game.all_walls, 'x')
        self.hit_rect.centery = self.pos.y
        collide_with_stuff(self, self.game.all_walls, 'y')
        # collide_with_stuff(self, self.game.all_mobs, 'x')
        # collide_with_stuff(self, self.game.all_mobs, 'y')
    
        self.rect.center = self.hit_rect.center
        
        self.inv = True
        now = pg.time.get_ticks()

        if self.inv and now - self.hit_time > 500:
            self.inv = False
        
        
        if self.agg > 0:
            traitors = pg.sprite.spritecollide(self, self.game.all_mobs, False)
            for traitor in traitors:
                if traitor is not self and traitor.agg <= 0 and self.inv == False:
                    self.health -= 2
                    self.inv = True
                    
        if self.agg <= 0:
            traitors = pg.sprite.spritecollide(self, self.game.all_mobs, False)
            for traitor in traitors:
                if traitor is not self and traitor.agg > 0 and self.inv == False:
                    self.health -= 2
                    self.inv = True
                
        pew_hits = pg.sprite.spritecollide(self, self.game.all_pews, False)
        for pew in pew_hits:
            if pew.active == True:
                self.health -= pew.dmg
                self.struck_happened = True
            
        if not pew_hits:
            self.struck_happened = False
            
        if self.health <= 0:
            self.kill()
            
class Mob(Sprite):
    # many of this is the same as the frog class
    def __init__(self, game, x, y, agg_tp):
        self.groups = game.all_sprites, game.all_mobs
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.image = self.spritesheet.get_image(0,TILESIZE,TILESIZE, TILESIZE)
        # self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        
        self.speed = 80
        self.base_speed = 80
        self.vel = vec(0,0)
        self.pos = vec(x,y) * TILESIZE
        self.hit_rect = MOB_HIT_RECT.copy()
        self.current_frame = 0
        self.last_update = 0
        self.type = randint(1,100)
        # the three types are the from easy to hard to tame
        if self.type <= 35:
            self.tm_agg = 3
            self.health = 3
            
        elif self.type <= 80:
            self.tm_agg = 2
            self.health = 5
            
        elif self.type <= 100:
            self.tm_agg = 1
            self.health = randint(5,7)
            
        if agg_tp == 1:
            self.agg = randint(1, 6)
            loyal = randint(0,1)
            if loyal == 0:
                self.stay_loyal = True
            
            else:
                self.stay_loyal = False
                
        elif agg_tp == 2:
            self.agg = randint(8,10)
            self.stay_loyal = False
            
        elif agg_tp == 3:
            self.agg = randint(1, 5)
            loyal = randint(0,1)
            if loyal == 0:
                self.stay_loyal = True
            
            else:
                self.stay_loyal = False
            
        self.att = True
        self.inv = False
        self.hit_time = 0
        
        self.last_bite = 0
        self.bite_duration = 250
        self.struck_happened = False
        self.facing_right = True
        self.load_images()
        self.current_color = (255, 92, 92)
        self.wander_timer = 0
        self.wander_cooldown = 1500
        
    def load_images(self):
        if self.type <= 35:
            self.idle_frames = [self.spritesheet.get_image(0,TILESIZE * 2, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,TILESIZE * 2, TILESIZE,TILESIZE)]
        elif self.type <= 80:
            self.idle_frames = [self.spritesheet.get_image(0,TILESIZE, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,TILESIZE, TILESIZE,TILESIZE)]
        elif self.type <= 100:
            self.idle_frames = [self.spritesheet.get_image(0,TILESIZE * 3, TILESIZE,TILESIZE), self.spritesheet.get_image(TILESIZE,TILESIZE * 3, TILESIZE,TILESIZE)]
             
                
            
    
    def draw_health_bar(self, surf):
        # not really draw health bar necause it also draws aggression bar on top
        if self.health < 0:
            self.health = 0
        BAR_LENGTH = TILESIZE
        BAR_HEIGHT = 4
        fill = (self.health / 5) * BAR_LENGTH
    
        outline_rect = pg.Rect(self.pos.x - BAR_LENGTH // 2, self.pos.y - TILESIZE, BAR_LENGTH, BAR_HEIGHT)
        fill_rect = pg.Rect(self.pos.x - BAR_LENGTH // 2, self.pos.y - TILESIZE, fill, BAR_HEIGHT)
        
        pg.draw.rect(surf, RED, fill_rect)
        # pg.draw.rect(surf, WHITE, outline_rect, 2)
        
        fill = (self.agg / 10) * BAR_LENGTH
    
        outline_rect = pg.Rect(self.pos.x - BAR_LENGTH // 2, self.pos.y - 40, BAR_LENGTH, BAR_HEIGHT)
        fill_rect = pg.Rect(self.pos.x - BAR_LENGTH // 2, self.pos.y - 40, fill, BAR_HEIGHT)
        
        pg.draw.rect(surf, ORANGE, fill_rect)
        # pg.draw.rect(surf, WHITE, outline_rect, 2)
        
    def animate(self):
            now = pg.time.get_ticks()
            # bottom = self.rect.bottom
            self.image = self.idle_frames[self.current_frame]
            # self.rect = self.image.get_rect()
            # self.rect.bottom = bottom
                
            bite_hit = pg.sprite.collide_rect(self, self.game.player)
            if bite_hit:
                self.current_frame = 1
                self.last_bite = now
                
            if self.current_frame == 1 and now - self.last_bite > self.bite_duration:
                self.current_frame = 0
                
            if self.facing_right == False:
                self.image = pg.transform.flip(self.image, True, False)
                
            
            

            # gb = int(max(0, min(200, ((5 - self.agg) / 7) * 255)))
            # new_color = (255, gb, gb)

            # pixels = pg.PixelArray(self.image)
            # pixels.replace(self.current_color, new_color, distance = 0.25)
            # pixels.close()
            
            # self.current_color = new_color
                
            
            # if self.struck_happened == True:
            #     # pixelarray can change all pixels of one color to another in an image
            #     pixels = pg.PixelArray(self.image)
            #     # the formula is pixels.replace(old rgb, new rgb)
            #     pixels.replace(RED, BLCK)
            #     pixels.close()
                    
    def sight(self, obj):
        my_pos = vec(self.rect.center)
        obj_pos = vec(obj.rect.center)
        sight_line = obj_pos - my_pos
        dist = sight_line.length()
        self.last_seen = vec(0,0)

        if sight_line == (0,0):
            return True
        
        max_sight_sq = (TILESIZE * 10) ** 2
        if (vec(obj.rect.center) - vec(self.rect.center)).length_squared() > max_sight_sq:
            return False
        
        # normalizing stuff gives the simplest version of a vector the direction only
        sight_dir = sight_line.normalize()
        check_rect = pg.Rect(0, 0, 4, 4)
        
        obj_dist = 0
        
        
        while obj_dist < dist:
            current_pos = my_pos + sight_dir * obj_dist
            check_rect.center = (current_pos.x, current_pos.y)
            for wall in self.game.all_walls:
                if check_rect.colliderect(wall.rect):
                    self.last_seen = current_pos - (sight_dir * 4)
                    return False

            obj_dist += 4

        return True        
    
    def behave(self, obj):
        # this code chunk processess how to change the reputation based on what item the enemy came into contact with
        food = pg.sprite.spritecollide(self, self.game.all_food, True)
        if food:
            self.agg -= self.tm_agg
        pew_hits = pg.sprite.spritecollide(self, self.game.all_pews, False)
        for pew in pew_hits:
            # if the spear was thrown and the enemy was already aggressive
            if pew.active == True and self.agg > 0:
                self.agg += 2
            # if the enemy was already passive
            elif pew.active == True and self.agg <= 0 and self.stay_loyal == False:
                # a loyal enemy does not grow aggressive once passive
                self.agg += 1
            
            
        # prompted Gemini: is there a way to keep a list of every thing seen and pick the object first seen
        # instead of always chosing between several mobs every frame
        # I used a similar method like this in the Bug class
        if self.agg <= 0:
            self.att = False
            other_mobs = (mob for mob in self.game.all_mobs if mob is not self)
            candidates = chain(self.game.all_bugs, self.game.all_food, other_mobs, [self.game.player])

            seen_target = next(
                (target for target in candidates if self.sight(target)),
                None,
            )
            
            if seen_target:
                self.follow(seen_target)
                
            else:
                self.wander()
            
        
        elif self.agg > 0:
            self.att = True
            candidates = chain([self.game.player], self.game.all_bugs, self.game.all_food)
            
            seen_target = next(
                (target for target in candidates if self.sight(target)),
                None,
            )
            
            if seen_target:
                self.follow(seen_target)
                
            else:
                self.wander()
    
    def wander(self):
        now = pg.time.get_ticks()
        if now - self.wander_timer >= self.wander_cooldown:
            self.wander_timer = now
            self.wander_cooldown = randint(700, 1400)
            if randint(0, 3) == 0:
                self.vel = vec(0, 0)
            else:
                # learned from gemini that unifrom picks a random angle in a full circle
                angle = uniform(0, 360)
                self.vel = vec(2, 0).rotate(angle)
                
        
                
    def follow(self, obj):
        direction = vec(obj.rect.centerx - self.rect.centerx, obj.rect.centery - self.rect.centery)
        if direction.length() > 0:
            direction = direction.normalize()
        self.vel = direction
    
    def update(self):
        if self.agg > 0:
            self.speed = self.base_speed + self.agg * 15
        if self.vel.x < 0:
            self.facing_right = False
        
        else:
            self.facing_right = True
            
        self.animate()
        
        # self.follow(self.game.player)
        self.behave(self.game.player)
        self.pos += self.vel * self.speed * self.game.dt
        self.hit_rect.centerx = self.pos.x
        collide_with_stuff(self, self.game.all_walls, 'x')
        self.hit_rect.centery = self.pos.y
        collide_with_stuff(self, self.game.all_walls, 'y')
        # collide_with_stuff(self, self.game.all_mobs, 'x')
        # collide_with_stuff(self, self.game.all_mobs, 'y')
    
        self.rect.center = self.hit_rect.center
        
        self.inv = True
        now = pg.time.get_ticks()

        if self.inv and now - self.hit_time > 500:
            self.inv = False
        
        
        if self.agg > 0:
            traitors = pg.sprite.spritecollide(self, self.game.all_mobs, False)
            for traitor in traitors:
                if traitor is not self and traitor.agg <= 0 and self.inv == False:
                    self.health -= 2
                    self.inv = True
                    
        if self.agg <= 0:
            traitors = pg.sprite.spritecollide(self, self.game.all_mobs, False)
            for traitor in traitors:
                if traitor is not self and traitor.agg > 0 and self.inv == False:
                    self.health -= 2
                    self.inv = True
                
        pew_hits = pg.sprite.spritecollide(self, self.game.all_pews, False)
        for pew in pew_hits:
            if pew.active == True:
                self.health -= pew.dmg
                self.struck_happened = True
            
        if not pew_hits:
            self.struck_happened = False
            
        if self.health <= 0:
            self.kill()
            
class Bug(Sprite):
    # this is my moving food source
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_bugs
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.image = self.spritesheet.get_image(0,TILESIZE * 3,TILESIZE, TILESIZE)
        # self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.vel = vec(0,0)
        self.pos = vec(x,y) * TILESIZE
        self.hit_rect = MOB_HIT_RECT.copy()
        self.current_frame = 0
        self.last_update = 0
        self.facing_right = True
        self.vis_radius = TILESIZE * 5
        self.scramble_timer = 0
        self.scramble_duration = 800  # Scramble for 0.6 seconds (600 ms)
        self.scramble_vel = vec(0,0)
        type = randint(1,100)
        # chance for bug to be albino and special 80% of time, its just normal
        if type <= 80:
            self.type = 1
            self.speed = 200
            self.scramble_speed = 1.3
        else:
            self.type = 2
            self.speed = 300
            self.scramble_speed = 1.8
        self.load_images()
        
    def load_images(self):
        self.idle_frames = [
            self.spritesheet.get_image(0, TILESIZE * 7, TILESIZE, TILESIZE),
            self.spritesheet.get_image(TILESIZE, TILESIZE * 7, TILESIZE, TILESIZE)
        ]
        
        if self.type == 1:
            self.current_frame = 0
        else:
            self.current_frame = 1

    def animate(self):
        # just grab the chosen frame and handle flipping
        self.image = self.idle_frames[self.current_frame]
        
        if not self.facing_right:
            self.image = pg.transform.flip(self.image, True, False)

                    
    def sight(self, obj):
        my_pos = vec(self.rect.center)
        obj_pos = vec(obj.rect.center)
        sight_line = obj_pos - my_pos
        dist = sight_line.length()
        self.last_seen = vec(0,0)
        
        if dist > self.vis_radius:
            return False

        if dist == 0:
            return True
        
        # normalizing stuff gives the simplest version of a vector the direction only
        sight_dir = sight_line.normalize()
        check_rect = pg.Rect(0, 0, 4, 4)
        
        obj_dist = 0
        
        
        while obj_dist < dist:
            current_pos = my_pos + sight_dir * obj_dist
            check_rect.center = (current_pos.x, current_pos.y)
            for wall in self.game.all_walls:
                if check_rect.colliderect(wall.rect):
                    self.last_seen = current_pos - (sight_dir * 4)
                    return False

            obj_dist += 4

        return True
    
    # this behave is much shorter because there is no reputation 
    def behave(self, obj):
        seen_mob = next(
            (mob for mob in self.game.all_mobs if mob is not self and self.sight(mob)),
            None
        )
        
        if seen_mob:
            self.run(seen_mob)
        else:
            self.run(obj)
                
    def run(self, obj):
        # this method is a lot bigger because the food runs
        now = pg.time.get_ticks()
        wall_hits = pg.sprite.spritecollide(self, self.game.all_walls, False)

        # if the bug gets cornered it picks a direction away from the player or the wall and runs there for a few seconds
        if wall_hits and now - self.scramble_timer > self.scramble_duration:
            self.scramble_timer = now
            wall = wall_hits[0]  # Get the wall we just hit
            
            # prompted Gemini: how can i push the vector away from the wall
            # so the scramble does not seem parallel to th walls
            push_away = vec(self.rect.centerx - wall.rect.centerx, 
                            self.rect.centery - wall.rect.centery)
            
            if push_away.length() > 0:
                push_away = push_away.normalize()
            else:
                push_away = vec(choice([-1, 1]), choice([-1, 1])).normalize()
            
            away_from_player = vec(self.rect.centerx - self.game.player.rect.centerx, self.rect.centery - self.game.player.rect.centery)
            if away_from_player.length() > 0:
                away_from_player = away_from_player.normalize()
            else:
                away_from_player = vec(0, 0)

            # this is where gemini combined the push and the scramble vel
            # 1.5 parts outward push + 1.0 part random spread
            random_spread = vec(uniform(-1, 1), uniform(-1, 1))
            scramble_dir = (push_away * 1.5 + away_from_player * 1.5 + random_spread).normalize()
            
            self.scramble_vel = scramble_dir * self.scramble_speed


        if now - self.scramble_timer < self.scramble_duration:
            self.vel = self.scramble_vel
        else:
            direction = vec(self.rect.centerx - obj.rect.centerx, self.rect.centery - obj.rect.centery)
            if direction.length() > 0:
                direction = direction.normalize()
            self.vel = direction

                
    def update(self):
        if self.vel.x < 0:
            self.facing_right = False
        
        else:
            self.facing_right = True
            
        self.animate()
        
        # self.follow(self.game.player)
        self.behave(self.game.player)
        self.pos += self.vel * self.speed * self.game.dt
        self.hit_rect.centerx = self.pos.x
        collide_with_stuff(self, self.game.all_walls, 'x')
        self.hit_rect.centery = self.pos.y
        collide_with_stuff(self, self.game.all_walls, 'y')
        # collide_with_stuff(self, self.game.all_mobs, 'x')
        # collide_with_stuff(self, self.game.all_mobs, 'y')
    
        self.rect.center = self.hit_rect.center
                
        pew_hits = pg.sprite.spritecollide(self, self.game.all_pews, False)
        for pew in pew_hits:
            if pew.active == True:
                self.kill()
                
        mob_hits = pg.sprite.spritecollide(self, self.game.all_mobs, False)
        if mob_hits:
            self.kill()
 
class Particle(Sprite):
    def __init__(self, game, x, y, cooldown, color):
        self.groups = game.all_sprites, game.all_particles
        Sprite.__init__(self, self.groups)
        self.game = game
        self.image = pg.Surface((TILESIZE/8, TILESIZE/8))
        self.image.fill(color)
        self.rect = self.image.get_rect()
        self.vel = vec(randint(60, 80), 0).rotate(randint(0, 360))
        self.pos = vec(x,y)
        self.rect.center = self.pos
        self.speed = 8
        self.cooldown = cooldown
        self.countdown = Cooldown()
        self.countdown.event_time = floor(pg.time.get_ticks()/1000)
        # print("I created a particle!")
        # print(self.rect.x)
        # print(self.rect.y)
    
    def update(self):
        self.countdown.ticking()
        self.pos += self.vel * self.speed * self.game.dt
        if self.countdown.delta > self.cooldown:
            self.kill()
            # print(str(len(self.game.all_particles)))
            
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y
    
class Wall(Sprite):
    def __init__(self, game, x, y, angle):
        self.groups = game.all_sprites, game.all_walls
        Sprite.__init__(self, self.groups)
        self.game = game
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        base_image = self.spritesheet.get_image(TILESIZE,TILESIZE * 9,TILESIZE, TILESIZE)
        # self.image.set_colorkey(BLACK)
        self.image = pg.transform.rotate(base_image, angle)
        self.rect = self.image.get_rect()
        # self.image.fill(LIGHT_GRAY)
        # self.rect = self.image.get_rect()
        self.vel = vec(0,0) 
        self.pos = vec(x,y) * TILESIZE
        self.rect.center = self.pos

class FloorTile(Sprite):
    def __init__(self, game, x, y, color):
        self.groups = game.all_sprites, game.all_tiles
        Sprite.__init__(self, self.groups)
        self.game = game
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image.fill(color)
        self.rect = self.image.get_rect()
        self.vel = vec(0,0) 
        self.pos = vec(x,y) * TILESIZE
        self.rect.center = self.pos

class Coin(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_coins
        Sprite.__init__(self, self.groups)
        self.game = game
        self.image = pg.Surface((TILESIZE, TILESIZE))
        pg.draw.circle(self.image, GOLD, (TILESIZE/4, TILESIZE/4), TILESIZE/4)
        # pg.draw.ellipse(self.image, GOLD, (TILESIZE/2, TILESIZE/2), TILESIZE/2)
        self.image.set_colorkey(BLCK)
        # self.image.fill(GOLD)
        self.rect = self.image.get_rect()
        self.vel = vec(0,0) 
        self.pos = vec(x,y) * TILESIZE
        self.rect.center = self.pos