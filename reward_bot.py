import discord
import os
import asyncio
import json
from dotenv import load_dotenv
from discord.ui import Button, View, Modal, TextInput
from keep_alive import keep_alive # Import keep_alive

# โหลดค่า Token
load_dotenv('.env.reward')
TOKEN = os.getenv('DISCORD_TOKEN')

# ตั้งค่า Intents
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

# --- Config & Files ---
CATEGORY_BUY = "Tickets Buy"
CATEGORY_SELL = "Tickets Sell"
STAFF_ROLE_ID = 1466884740626907168 
POINTS_FILE = "points_db.json"
REWARDS_FILE = "rewards_db.json"
TICKET_COUNTER_FILE = "ticket_count.txt"
CONFIG_FILE = "ticket_config.json"

# --- Database Functions ---
def load_json(filename):
    if not os.path.exists(filename):
        return {}
    with open(filename, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def add_points(user_id, amount):
    data = load_json(POINTS_FILE)
    uid = str(user_id)
    if uid not in data:
        data[uid] = 0
    data[uid] += amount
    save_json(POINTS_FILE, data)
    return data[uid]

def get_points(user_id):
    data = load_json(POINTS_FILE)
    return data.get(str(user_id), 0)

def get_next_ticket_number():
    if not os.path.exists(TICKET_COUNTER_FILE):
        with open(TICKET_COUNTER_FILE, "w") as f:
            f.write("0")
    with open(TICKET_COUNTER_FILE, "r") as f:
        try: count = int(f.read())
        except: count = 0
    count += 1
    with open(TICKET_COUNTER_FILE, "w") as f: f.write(str(count))
    return f"{count:04d}"
    return f"{count:04d}"

def load_config():
    if not os.path.exists(CONFIG_FILE):
        default_config = {
            "buy": "สวัสดีครับ แจ้งรายการที่ต้องการซื้อได้เลยครับ",
            "sell": "สวัสดีครับ แจ้งรายการที่ต้องการขายพร้อมเสนอราคาได้เลยครับ"
        }
        save_config(default_config)
        return default_config
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_config(config_data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config_data, f, ensure_ascii=False, indent=4)

# --- Modal: ช่องกรอกคะแนนเอง ---
class CustomPointModal(Modal, title="กรอกจำนวนพอยต์ที่ต้องการให้"):
    points_input = TextInput(label="จำนวนพอยต์", placeholder="ใส่ตัวเลข เช่น 10, 50, 100", min_length=1, max_length=5)

    def __init__(self, target_user, view):
        super().__init__()
        self.target_user = target_user
        self.view = view # อ้างอิงกลับไปที่ View หลักเพื่อสั่งปิดห้อง

    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = int(self.points_input.value)
            if amount <= 0: raise ValueError
            
            total = add_points(self.target_user.id, amount)
            try:
                embed = discord.Embed(title="ได้รับพอยต์", description=f"ได้รับ: +{amount} พอยต์\nรวมสะสม: {total} พอยต์", color=0xFFD700)
                await self.target_user.send(embed=embed)
            except: pass

            await interaction.response.send_message(f"ให้ {amount} พอยต์ เรียบร้อย กำลังปิดห้อง", ephemeral=False)
            await asyncio.sleep(3)
            await self.view.close_channel(interaction) # เรียกฟังก์ชันปิดห้องจาก View
            
        except ValueError:
            await interaction.response.send_message("กรุณาใส่ตัวเลขที่ถูกต้อง (จำนวนเต็มบวกเท่านั้น)", ephemeral=True)

# --- UI: ให้คะแนนตอนปิด Ticket ---
class PointGrantView(View):
    def __init__(self, target_user: discord.User, channel: discord.TextChannel):
        super().__init__(timeout=None)
        self.target_user = target_user
        self.channel = channel

    async def close_channel(self, interaction):
        # ฟังก์ชันช่วยสำหรับปิดห้อง (เรียกจาก Modal ได้)
        try:
             await self.channel.delete()
        except:
             pass

    async def grant_and_close(self, interaction, amount):
        total = add_points(self.target_user.id, amount)
        try:
            embed = discord.Embed(title="ได้รับพอยต์", description=f"ได้รับ: +{amount} พอยต์\nรวมสะสม: {total} พอยต์", color=0xFFD700)
            await self.target_user.send(embed=embed)
        except: pass

        await interaction.response.send_message(f"ให้ {amount} พอยต์ เรียบร้อย กำลังปิดห้อง", ephemeral=False)
        await asyncio.sleep(3)
        await self.close_channel(interaction)

    # ปุ่มให้คะแนน 1-5 แบบไม่มี Emoji
    @discord.ui.button(label="1", style=discord.ButtonStyle.primary)
    async def p1(self, interaction: discord.Interaction, btn: Button): await self.grant_and_close(interaction, 1)

    @discord.ui.button(label="2", style=discord.ButtonStyle.primary)
    async def p2(self, interaction: discord.Interaction, btn: Button): await self.grant_and_close(interaction, 2)

    @discord.ui.button(label="3", style=discord.ButtonStyle.primary)
    async def p3(self, interaction: discord.Interaction, btn: Button): await self.grant_and_close(interaction, 3)

    @discord.ui.button(label="4", style=discord.ButtonStyle.primary)
    async def p4(self, interaction: discord.Interaction, btn: Button): await self.grant_and_close(interaction, 4)

    @discord.ui.button(label="5", style=discord.ButtonStyle.primary)
    async def p5(self, interaction: discord.Interaction, btn: Button): await self.grant_and_close(interaction, 5)

    # ปุ่มกรอกเอง
    @discord.ui.button(label="กรอกเอง", style=discord.ButtonStyle.secondary)
    async def custom_points(self, interaction: discord.Interaction, btn: Button):
        await interaction.response.send_modal(CustomPointModal(self.target_user, self))

    # ไม่ให้คะแนน
    @discord.ui.button(label="ไม่ให้พอยต์ (ปิดเลย)", style=discord.ButtonStyle.danger)
    async def no_points(self, interaction: discord.Interaction, btn: Button):
        await interaction.response.send_message("ไม่มีการให้พอยต์ กำลังปิดห้อง", ephemeral=False)
        await asyncio.sleep(3)
        await self.close_channel(interaction)

# --- UI: ปิด Ticket ---
class CloseTicketView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="ปิด Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket_init")
    async def init_close(self, interaction: discord.Interaction, button: Button):
        target_user = None
        for member in interaction.channel.members:
            if not member.bot and member.guild_permissions.administrator == False:
                 target_user = member
                 break
        if not target_user: target_user = interaction.user

        embed = discord.Embed(
            title="จบการซื้อขาย / บริการ",
            description=f"คุณต้องการให้พอยต์กับลูกค้า **{target_user.name}** หรือไม่?\n(ลูกค้าคนนี้มีแต้มสะสมปัจจุบัน: {get_points(target_user.id)})",
            color=0x5865F2
        )
        await interaction.response.send_message(embed=embed, view=PointGrantView(target_user, interaction.channel), ephemeral=True)

# --- Role System ---
class RoleButton(Button):
    def __init__(self, label, role_id, style=discord.ButtonStyle.primary, custom_id=None):
        super().__init__(label=label, style=style, custom_id=custom_id)
        self.role_id = role_id

    async def callback(self, interaction: discord.Interaction):
        role = interaction.guild.get_role(self.role_id)
        if role is None:
            await interaction.response.send_message("❌ ไม่พบยศนี้ในเซิร์ฟเวอร์", ephemeral=True)
            return

        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"ลบยศ **{role.name}** ออกแล้ว", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"เพิ่มยศ **{role.name}** ให้แล้ว", ephemeral=True)
        
        # รอ 60 วินาทีแล้วลบข้อความ
        await asyncio.sleep(60)
        try:
            await interaction.delete_original_response()
        except:
            pass

class RoleView(View):
    def __init__(self):
        super().__init__(timeout=None)
        # แก้ไข ID ยศตรงนี้ (1466885076229820521)
        self.add_item(RoleButton(label="รับยศ Member EZM", role_id=1466885076229820521, style=discord.ButtonStyle.success, custom_id="role_member"))

# --- UI: Ticket ปุ่มเปิดห้อง ---
class TicketView(View):
    def __init__(self):
        super().__init__(timeout=None) 

    async def create_ticket(self, interaction: discord.Interaction, topic_th, target_category_name):
        await interaction.response.defer(ephemeral=True)
        user = interaction.user
        guild = interaction.guild
        
        category = discord.utils.get(guild.categories, name=target_category_name)
        if not category: category = await guild.create_category(target_category_name)

        ticket_number = get_next_ticket_number()
        ticket_channel_name = f"ticket-{ticket_number}"
        
        if discord.utils.get(guild.text_channels, name=ticket_channel_name):
             ticket_number = get_next_ticket_number()
             ticket_channel_name = f"ticket-{ticket_number}"

        staff_role = guild.get_role(STAFF_ROLE_ID)
        
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        if staff_role: overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        channel = await guild.create_text_channel(name=ticket_channel_name, category=category, overwrites=overwrites)

        config = load_config()
        # ดึงข้อความตามประเภท buy หรือ sell (ใช้คำสั่ง !set_buy / !set_sell แก้ได้)
        ticket_type = "buy" if "Buy" in target_category_name else "sell"
        welcome_msg = config.get(ticket_type, "สวัสดีครับ มีอะไรให้ช่วยบอกได้เลย")

        embed = discord.Embed(
            title=f"หัวข้อ: {topic_th}",
            description=f"{welcome_msg}\n\nTicket ID: `#{ticket_number}`",
            color=0x00FF00 if ticket_type == "buy" else 0xFFA500
        )
        await channel.send(f"{user.mention} {staff_role.mention if staff_role else ''}", embed=embed, view=CloseTicketView())
        
        # แจ้งเตือนเปิดห้อง (ลบใน 60 วิ)
        msg = await interaction.followup.send(f"✅ เปิดห้องแล้ว: {channel.mention}", ephemeral=True)
        await asyncio.sleep(60)
        try: await msg.delete() 
        except: pass

    @discord.ui.button(label="ติดต่อซื้อ (Buy)", style=discord.ButtonStyle.success, custom_id="btn_buy")
    async def buy(self, interaction: discord.Interaction, btn: Button):
        await self.create_ticket(interaction, "ติดต่อซื้อ", CATEGORY_BUY)

    @discord.ui.button(label="ติดต่อขาย (Sell)", style=discord.ButtonStyle.secondary, custom_id="btn_sell")
    async def sell(self, interaction: discord.Interaction, btn: Button):
        await self.create_ticket(interaction, "ติดต่อขาย", CATEGORY_SELL)

# --- UI: กระดานรางวัล ---
class RewardBoardView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="เช็คพอยต์ของฉัน", style=discord.ButtonStyle.primary, custom_id="check_points")
    async def check_points(self, interaction: discord.Interaction, button: Button):
        pts = get_points(interaction.user.id)
        await interaction.response.send_message(f"คุณ {interaction.user.mention} มีแต้มสะสม: **{pts}** พอยต์", ephemeral=True)
        await asyncio.sleep(60)
        try: await interaction.delete_original_response()
        except: pass

client = discord.Client(intents=intents)

@client.event
async def on_ready():
    print(f'Bot Reward & Ticket Ready: {client.user}')
    client.add_view(TicketView())
    client.add_view(CloseTicketView())
    client.add_view(RewardBoardView())
    client.add_view(RoleView())

@client.event
async def on_message(message):
    if not message.author.guild_permissions.administrator: return

    elif message.content.startswith('!set_'):
        config = load_config()
        if message.content.startswith('!set_buy'):
            args = message.content.split(' ', 1)
            if len(args) == 2:
                config['buy'] = args[1]
                save_config(config)
                await message.channel.send(f"✅ ตั้งข้อความ **ซื้อ** เป็น:\n> {args[1]}")
            else:
                await message.channel.send(f"ℹ️ ข้อความ **ซื้อ** ปัจจุบันคือ:\n> {config.get('buy')}\n\n")

        elif message.content.startswith('!set_sell'):
            args = message.content.split(' ', 1)
            if len(args) == 2:
                config['sell'] = args[1]
                save_config(config)
                await message.channel.send(f"✅ ตั้งข้อความ **ขาย** เป็น:\n> {args[1]}")
            else:
                await message.channel.send(f"ℹ️ ข้อความ **ขาย** ปัจจุบันคือ:\n> {config.get('sell')}\n\n")

    elif message.content == '!setup_ticket':
        embed = discord.Embed(title="ติดต่อทีมงาน / ซื้อ-ขาย", description="กดปุ่มเพื่อเปิด Ticket", color=0x5865F2)
        await message.channel.send(embed=embed, view=TicketView())
        await message.delete()

    elif message.content == '!setup_roles':
        embed = discord.Embed(title="รับยศ Role", description="กดปุ่มด้านล่างเพื่อรับ/ลบยศ", color=0x00FF00)
        await message.channel.send(embed=embed, view=RoleView())
        await message.delete()

    elif message.content == '!setup_rewards':
        rewards = load_json(REWARDS_FILE)
        desc = "**รายการของรางวัล:**\n"
        if not rewards:
            desc += "(ยังไม่มีรางวัล)\n"
        else:
            for name, info in rewards.items():
                desc += f"🔹 **{name}**: ใช้ `{info['cost']}` พอยต์\n"
        
        embed = discord.Embed(title="ร้านค้าแลกพอยต์ (Reward Shop)", description=desc, color=0xFFD700)
        await message.channel.send(embed=embed, view=RewardBoardView())
        await message.delete()

    elif message.content.startswith('!add_reward'):
        try:
            args = message.content.split(' ')
            cost = int(args[-1])
            name = " ".join(args[1:-1])
            data = load_json(REWARDS_FILE)
            data[name] = {"cost": cost}
            save_json(REWARDS_FILE, data)
            await message.channel.send(f"เพิ่มรางวัล **{name}** (ราคา {cost} พอยต์) แล้ว!")
        except:
             await message.channel.send("วิธีใช้: `!add_reward ชื่อสินค้า ราคาพอยต์`")

    elif message.content.startswith('!del_reward'):
        name = message.content.replace('!del_reward ', '')
        data = load_json(REWARDS_FILE)
        if name in data:
            del data[name]
            save_json(REWARDS_FILE, data)
            await message.channel.send(f"ลบรางวัล **{name}** แล้ว")
        else:
            await message.channel.send(f"ไม่พบรางวัลชื่อ {name}")

# --- ส่วนต้อนรับ (Welcome) ---
@client.event
async def on_member_join(member):
    # ค้นหาห้อง welcome หรือ general
    channel = discord.utils.get(member.guild.text_channels, name='welcome')
    if not channel:
        channel = discord.utils.get(member.guild.text_channels, name='general')
    
    if channel:
        embed = discord.Embed(
            title=f"ยินดีต้อนรับสู่ {member.guild.name}!",
            description=f"สวัสดีคุณ {member.mention} ยินดีที่ได้รู้จักครับ",
            color=0x00FF00
        )
        if member.display_avatar:
            embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)

# --- ส่วนแจ้งเตือนคนออก (Leave) ---
@client.event
async def on_member_remove(member):
    # ค้นหาห้อง goodbye, leave หรือ general
    channel = discord.utils.get(member.guild.text_channels, name='goodbye')
    if not channel:
        channel = discord.utils.get(member.guild.text_channels, name='leave')
    if not channel:
        channel = discord.utils.get(member.guild.text_channels, name='general')
    
    if channel:
        embed = discord.Embed(
            title=f"ลาก่อน... {member.name}",
            description=f"คุณ {member.mention} ได้ออกจากเซิร์ฟเวอร์แล้ว ไว้กลับมาใหม่นะ",
            color=0xFF0000
        )
        if member.display_avatar:
            embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)

if TOKEN:
    keep_alive() # Start Web Server
    client.run(TOKEN)
else:
    print("ไม่พบ Token ใน .env.reward")
