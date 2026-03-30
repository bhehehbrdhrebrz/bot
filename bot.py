import discord
from discord.ext import commands
from discord import app_commands
import json
import asyncio
from datetime import datetime, timedelta
import logging
from typing import Optional, Literal

# Logging konfigurieren
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Config laden
with open('config.json', 'r') as f:
    config = json.load(f)

class SuccessHubBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        
        super().__init__(command_prefix='!', intents=intents)
        
    async def setup_hook(self):
        """Synct die Slash Commands"""
        await self.tree.sync()
        logger.info("Slash Commands synchronisiert")
        
    async def on_ready(self):
        """Wird ausgeführt, wenn der Bot bereit ist"""
        logger.info(f'{self.user} ist online!')
        logger.info(f'Bot ID: {self.user.id}')
        
        # Status setzen
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="Success Hub | /help"
            )
        )

bot = SuccessHubBot()

# ==================== WILLKOMMENSSYSTEM ====================

@bot.event
async def on_member_join(member):
    """Wird ausgeführt, wenn ein neues Mitglied beitritt"""
    try:
        channel = bot.get_channel(config['welcome_channel_id'])
        if not channel:
            logger.error(f"Willkommenschannel nicht gefunden: {config['welcome_channel_id']}")
            return
        
        # Mitglieder-Statistiken
        guild = member.guild
        total_members = guild.member_count
        users = sum(1 for m in guild.members if not m.bot)
        bots = total_members - users
        
        # Beitrittszeit
        joined_ago = (datetime.now() - member.joined_at.replace(tzinfo=None)).total_seconds()
        if joined_ago < 60:
            joined_time = "gerade eben"
        elif joined_ago < 3600:
            minutes = int(joined_ago // 60)
            joined_time = f"vor {minutes} Minute{'n' if minutes > 1 else ''}"
        else:
            hours = int(joined_ago // 3600)
            joined_time = f"vor {hours} Stunde{'n' if hours > 1 else ''}"
        
        # Embed erstellen
        embed = discord.Embed(
            color=discord.Color.from_rgb(46, 204, 113),
            timestamp=datetime.now()
        )
        
        # Server-Icon oben rechts
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        
        # Bannerbild unten
        if config.get('banner_url'):
            embed.set_image(url=config['banner_url'])
        
        # Willkommenstext
        embed.description = f"""🎉 **WILLKOMMEN IN SUCCESS HUB!**
{member.mention}, willkommen auf **SUCCESS HUB**!

━━━━━━━━━━━━━━━━━━━━
📋 **MITGLIEDER STATISTIK**
━━━━━━━━━━━━━━━━━━━━
┌ 👤 Neues Mitglied: {member.name}
├ 🆔 User ID: {member.id}
├ 📊 Mitglieder: {total_members}
├ 👥 User: {users}
├ 🤖 Bots: {bots}
└ 📅 Beigetreten: {joined_time}

━━━━━━━━━━━━━━━━━━━━
📌 **WICHTIGE INFOS**
━━━━━━━━━━━━━━━━━━━━
• Lese dir die Regeln durch
• Stelle dich kurz vor
• Bei Fragen nutze das Ticket-System

━━━━━━━━━━━━━━━━━━━━
🎮 **VIEL ERFOLG AUF SUCCESS HUB!**
━━━━━━━━━━━━━━━━━━━━"""
        
        embed.set_footer(text="Success Hub", icon_url=bot.user.display_avatar.url)
        
        await channel.send(content=member.mention, embed=embed)
        logger.info(f"Willkommensnachricht für {member.name} gesendet")
        
        # Auto-Rolle vergeben (optional)
        if config.get('auto_role_id'):
            role = guild.get_role(config['auto_role_id'])
            if role:
                await member.add_roles(role)
                logger.info(f"Auto-Rolle {role.name} an {member.name} vergeben")
        
    except Exception as e:
        logger.error(f"Fehler beim Willkommenssystem: {e}")

# ==================== TICKET BUTTON VIEW ====================

class TicketTypeView(discord.ui.View):
    """View für Ticket-Typ-Auswahl"""
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Support", style=discord.ButtonStyle.primary, emoji="🆘", custom_id="support_ticket")
    async def support_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.create_ticket(interaction, "support")
    
    @discord.ui.button(label="Buy", style=discord.ButtonStyle.success, emoji="💰", custom_id="buy_ticket")
    async def buy_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.create_ticket(interaction, "buy")
    
    @discord.ui.button(label="Customer", style=discord.ButtonStyle.secondary, emoji="⭐", custom_id="customer_ticket")
    async def customer_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.create_ticket(interaction, "customer")
    
    async def create_ticket(self, interaction: discord.Interaction, ticket_type: str):
        """Erstellt ein Ticket basierend auf dem Typ"""
        try:
            # Kategorie basierend auf Ticket-Typ auswählen
            if ticket_type == "support":
                category_id = config['support_category_id']
                ticket_name = f"support-{interaction.user.name}"
                title = "🆘 Support Ticket"
                color = discord.Color.from_rgb(52, 152, 219)
                description = f"""
{interaction.user.mention},

Thank you for creating a **Support Ticket**! Our support team will assist you as soon as possible.

**Please describe your issue in detail:**
• What problem are you experiencing?
• When did it start?
• Any error messages?

━━━━━━━━━━━━━━━━━━━━
**Support Team:** {interaction.guild.get_role(config['support_role_id']).mention} will be notified
━━━━━━━━━━━━━━━━━━━━

⚠️ **Important:** Troll tickets will be banned immediately!
                """
            elif ticket_type == "buy":
                category_id = config['buy_category_id']
                ticket_name = f"buy-{interaction.user.name}"
                title = "💰 Purchase / Buy Ticket"
                color = discord.Color.from_rgb(46, 204, 113)
                description = f"""
{interaction.user.mention},

Thank you for your interest in purchasing! Our sales team will assist you shortly.

**Please provide the following information:**
• Which product/service are you interested in?
• Do you have any questions before purchasing?
• Preferred payment method?

━━━━━━━━━━━━━━━━━━━━
**Sales Team:** {interaction.guild.get_role(config['support_role_id']).mention} will be notified
━━━━━━━━━━━━━━━━━━━━

💳 **Available Products:** Use `/produkte` to see our product list
                """
            else:  # customer
                category_id = config['customer_category_id']
                ticket_name = f"customer-{interaction.user.name}"
                title = "⭐ Customer Support Ticket"
                color = discord.Color.from_rgb(155, 89, 182)
                description = f"""
{interaction.user.mention},

Welcome to **Customer Support**! We're here to help you with your existing purchases.

**Please let us know:**
• What product did you purchase?
• What do you need help with?
• Order ID (if available)

━━━━━━━━━━━━━━━━━━━━
**Customer Support:** {interaction.guild.get_role(config['support_role_id']).mention} will be notified
━━━━━━━━━━━━━━━━━━━━

🎁 **Premium Customers:** You get priority support!
                """
            
            # Kategorie holen
            category = bot.get_channel(category_id)
            if not category:
                await interaction.response.send_message("❌ Ticket-System ist nicht richtig konfiguriert! Bitte kontaktiere einen Admin.", ephemeral=True)
                logger.error(f"Kategorie nicht gefunden: {category_id}")
                return
            
            # Prüfen ob User bereits ein offenes Ticket hat
            existing_ticket = discord.utils.get(category.channels, name=ticket_name.lower())
            if existing_ticket:
                await interaction.response.send_message(f"❌ Du hast bereits ein offenes Ticket: {existing_ticket.mention}", ephemeral=True)
                return
            
            # Berechtigungen für den Ticket-Channel
            overwrites = {
                interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
                interaction.user: discord.PermissionOverwrite(
                    read_messages=True, 
                    send_messages=True, 
                    attach_files=True,
                    embed_links=True,
                    read_message_history=True
                ),
                interaction.guild.get_role(config['support_role_id']): discord.PermissionOverwrite(
                    read_messages=True, 
                    send_messages=True, 
                    attach_files=True,
                    embed_links=True,
                    read_message_history=True,
                    manage_messages=True
                )
            }
            
            # Ticket-Channel erstellen
            channel = await interaction.guild.create_text_channel(
                name=ticket_name.lower(),
                category=category,
                overwrites=overwrites,
                reason=f"{ticket_type.upper()} Ticket von {interaction.user.name}"
            )
            
            # Embed für das Ticket erstellen
            embed = discord.Embed(
                title=title,
                description=description,
                color=color,
                timestamp=datetime.now()
            )
            
            # Server-Icon oben rechts
            if interaction.guild.icon:
                embed.set_thumbnail(url=interaction.guild.icon.url)
            
            # Bannerbild unten
            if config.get('banner_url'):
                embed.set_image(url=config['banner_url'])
            
            # Footer mit Ticket-Info
            embed.set_footer(
                text=f"Ticket ID: {channel.name} | Erstellt: {interaction.user.name}",
                icon_url=bot.user.display_avatar.url
            )
            
            # Ticket-Informationen als Field hinzufügen
            embed.add_field(
                name="📋 **Ticket Information**",
                value=f"""
**Ticket Type:** {ticket_type.upper()}
**Created by:** {interaction.user.mention}
**Created at:** {datetime.now().strftime('%d.%m.%Y %H:%M')}
**Ticket ID:** #{channel.name}
                """,
                inline=False
            )
            
            # View mit Close-Button
            view = TicketCloseView()
            
            # Willkommensnachricht im Ticket senden
            await channel.send(
                content=f"{interaction.user.mention} {interaction.guild.get_role(config['support_role_id']).mention}",
                embed=embed,
                view=view
            )
            
            # Bestätigung an den User
            embed_confirm = discord.Embed(
                title="✅ Ticket erstellt!",
                description=f"Dein **{ticket_type.upper()} Ticket** wurde erfolgreich erstellt: {channel.mention}\n\nDas Support-Team wird sich in Kürze bei dir melden.",
                color=discord.Color.green()
            )
            await interaction.response.send_message(embed=embed_confirm, ephemeral=True)
            
            # Log in den Log-Channel (falls konfiguriert)
            if config.get('log_channel_id'):
                log_channel = bot.get_channel(config['log_channel_id'])
                if log_channel:
                    log_embed = discord.Embed(
                        title="🎫 Ticket erstellt",
                        description=f"**User:** {interaction.user.mention}\n**Typ:** {ticket_type.upper()}\n**Channel:** {channel.mention}",
                        color=discord.Color.green(),
                        timestamp=datetime.now()
                    )
                    await log_channel.send(embed=log_embed)
            
            logger.info(f"{ticket_type.upper()} Ticket für {interaction.user.name} erstellt: {channel.name}")
            
        except Exception as e:
            logger.error(f"Fehler beim Ticket-Erstellen ({ticket_type}): {e}")
            await interaction.response.send_message("❌ Fehler beim Erstellen des Tickets! Bitte versuche es später erneut.", ephemeral=True)

class TicketCloseView(discord.ui.View):
    """View für Ticket-Close-Button"""
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Ticket schließen", style=discord.ButtonStyle.danger, emoji="🔒", custom_id="close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Schließt das Ticket"""
        # Prüfen ob der User berechtigt ist (Ticket-Ersteller oder Support)
        if not interaction.user.guild_permissions.administrator:
            # Prüfen ob User der Ticket-Ersteller ist
            ticket_creator_name = interaction.channel.name.split('-', 1)[1] if '-' in interaction.channel.name else None
            if ticket_creator_name and ticket_creator_name != interaction.user.name:
                await interaction.response.send_message("❌ Nur der Ticket-Ersteller oder Admins können das Ticket schließen!", ephemeral=True)
                return
        
        # Bestätigungs-Embed
        embed = discord.Embed(
            title="🔒 Ticket wird geschlossen",
            description="Das Ticket wird in **5 Sekunden** geschlossen...",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)
        
        await asyncio.sleep(5)
        
        # Log vor dem Löschen
        if config.get('log_channel_id'):
            log_channel = bot.get_channel(config['log_channel_id'])
            if log_channel:
                log_embed = discord.Embed(
                    title="🔒 Ticket geschlossen",
                    description=f"**Ticket:** {interaction.channel.name}\n**Geschlossen von:** {interaction.user.mention}\n**Zeit:** {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                    color=discord.Color.red(),
                    timestamp=datetime.now()
                )
                
                # Nachrichtenverlauf sammeln (optional)
                messages = []
                async for message in interaction.channel.history(limit=50):
                    messages.append(f"{message.author.name}: {message.content[:100]}")
                
                if messages:
                    log_embed.add_field(
                        name="Letzte Nachrichten",
                        value="\n".join(messages[-10:])[:1024],
                        inline=False
                    )
                
                await log_channel.send(embed=log_embed)
        
        await interaction.channel.delete()
        logger.info(f"Ticket {interaction.channel.name} wurde von {interaction.user.name} geschlossen")

# ==================== TICKET COMMAND MIT AUSWAHL ====================

@bot.tree.command(name="ticket", description="Erstellt ein Support-Ticket")
async def ticket(interaction: discord.Interaction):
    """Zeigt das Ticket-Menü mit verschiedenen Optionen"""
    embed = discord.Embed(
        title="🎫 **Ticket System**",
        description="""
Wähle einen Ticket-Typ aus, um Support zu erhalten:

━━━━━━━━━━━━━━━━━━━━
**🆘 Support Ticket**
• Allgemeine Fragen
• Technische Probleme
• Hilfe & Support

**💰 Buy Ticket**
• Produktkauf
• Preisinformationen
• Zahlungsfragen

**⭐ Customer Ticket**
• Hilfe mit gekauften Produkten
• Zugangsprobleme
• Feedback zu Produkten
━━━━━━━━━━━━━━━━━━━━

⚠️ **Wichtig:** Troll-Tickets führen zu einem sofortigen Ban!
        """,
        color=discord.Color.from_rgb(52, 152, 219),
        timestamp=datetime.now()
    )
    
    # Server-Icon oben rechts
    if interaction.guild.icon:
        embed.set_thumbnail(url=interaction.guild.icon.url)
    
    # Bannerbild unten
    if config.get('banner_url'):
        embed.set_image(url=config['banner_url'])
    
    embed.set_footer(text="Success Hub Support", icon_url=bot.user.display_avatar.url)
    
    # View mit Ticket-Buttons
    view = TicketTypeView()
    
    await interaction.response.send_message(embed=embed, view=view)

# ==================== SLASH COMMANDS ====================

@bot.tree.command(name="regeln", description="Zeigt die Serverregeln an")
async def regeln(interaction: discord.Interaction):
    """Sendet die Serverregeln als Embed"""
    embed = discord.Embed(
        title="📜 **Serverregeln – Success Hub (Entrepreneur Community)**",
        color=discord.Color.from_rgb(52, 152, 219),
        description="""
1. 🤝 **Respekt & Professionalität**
   Dieser Server ist für Unternehmer und ambitionierte Menschen. Respektvoller und professioneller Umgang ist Pflicht.

2. 🧠 **Mehrwert statt Spam**
   Teile nur Inhalte, die echten Mehrwert bieten. Spam, sinnlose Nachrichten oder unnötige Diskussionen sind unerwünscht.

3. 📢 **Keine ungefragte Werbung**
   Eigenwerbung, DMs oder Promotion ohne Zustimmung sind verboten. Nutze dafür vorgesehene Bereiche (falls vorhanden).

4. 💼 **Business-Fokus**
   Halte dich an Themen rund um Business, Mindset, Wachstum und Erfolg. Off-Topic bitte vermeiden.

5. 🔒 **Vertraulichkeit**
   Geteilte Strategien, Ideen oder Zahlen bleiben im Server. Respektiere die Privatsphäre anderer Mitglieder.

6. 🚫 **Keine Negativität**
   Hate, Drama, toxisches Verhalten oder destruktive Kritik sind nicht erwünscht. Kritik = konstruktiv.

7. ⚖️ **Respektiere das Team**
   Moderatoren und Admins sorgen für Struktur und Qualität. Ihren Anweisungen ist Folge zu leisten.

8. 🛠️ **Keine unseriösen Angebote**
   Scams, Fake-Angebote oder „schnell reich werden“-Methoden sind strikt verboten.

9. 🚀 **Qualität vor Quantität**
   Weniger, aber wertvoller Content ist besser als viel belangloser Content.

10. 🚪 **Konsequenzen**
    Verstöße führen zu Verwarnungen oder Ausschluss – wir schützen die Qualität der Community.

---

✅ Mit dem Beitritt akzeptierst du diese Regeln.
🎯 Ziel: Wachstum, Netzwerk & Erfolg auf höchstem Level.
        """
    )
    
    embed.set_footer(text="Success Hub", icon_url=bot.user.display_avatar.url)
    embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else bot.user.display_avatar.url)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ankündigung", description="Sendet eine Ankündigung (nur Admin)")
@app_commands.default_permissions(administrator=True)
async def announcement(interaction: discord.Interaction, text: str):
    """Sendet eine Ankündigung als Embed"""
    embed = discord.Embed(
        title="📢 **Ankündigung**",
        description=text,
        color=discord.Color.from_rgb(241, 196, 15),
        timestamp=datetime.now()
    )
    
    embed.set_footer(text=f"Angekündigt von {interaction.user.name}", icon_url=interaction.user.display_avatar.url)
    embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else bot.user.display_avatar.url)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="updates", description="Sendet ein Update (nur Admin)")
@app_commands.default_permissions(administrator=True)
async def updates(interaction: discord.Interaction, text: str):
    """Sendet ein Update als Embed"""
    embed = discord.Embed(
        title="🔄 **Updates**",
        description=text,
        color=discord.Color.from_rgb(52, 152, 219),
        timestamp=datetime.now()
    )
    
    embed.set_footer(text=f"Update von {interaction.user.name}", icon_url=interaction.user.display_avatar.url)
    embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else bot.user.display_avatar.url)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="angebote", description="Zeigt aktuelle Angebote an")
async def angebote(interaction: discord.Interaction):
    """Zeigt aktuelle Angebote"""
    embed = discord.Embed(
        title="🔥 **Aktuelle Angebote**",
        color=discord.Color.from_rgb(231, 76, 60),
        description="""
**🚀 Starter-Paket**
- 30 Tage Premium-Zugang
- 1x kostenloses Coaching
- **Preis:~~49€~~ → 29€**

**💎 Business-Paket**
- 90 Tage Premium-Zugang
- 3x Coaching-Sessions
- Exklusive Masterclass
- **Preis:~~149€~~ → 99€**

**👑 Ultimate-Paket**
- Lifetime Premium
- Unbegrenztes Coaching
- 1:1 Mentoring
- **Preis:~~499€~~ → 299€**

*Alle Angebote sind zeitlich begrenzt!*
        """
    )
    
    embed.set_footer(text="Success Hub | Angebote", icon_url=bot.user.display_avatar.url)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="produkte", description="Zeigt verfügbare Produkte an")
async def produkte(interaction: discord.Interaction):
    """Zeigt Produkte mit Preisen"""
    embed = discord.Embed(
        title="📦 **Unsere Produkte**",
        color=discord.Color.from_rgb(155, 89, 182),
        description=""
    )
    
    # Produkt 1
    embed.add_field(
        name="**BUSINESS MASTERCLASS**",
        value="""––––––––––––––––––––

In dieser Masterclass lernst du alles über den Aufbau eines erfolgreichen Online-Business.

**FEATURES:**
• 50+ Video-Lektionen
• Arbeitsbücher & Templates
• Exklusive Community
• Lifetime-Zugang

––––––––––––––––––––

**PURCHASE PRICES:**
**149€** (einmalig)
––––––––––––––––––––""",
        inline=False
    )
    
    # Produkt 2
    embed.add_field(
        name="**MINDSET COACHING**",
        value="""––––––––––––––––––––

1:1 Coaching für deine persönliche und unternehmerische Entwicklung.

**FEATURES:**
• 5x 60-min Sessions
• Persönlicher Plan
• WhatsApp-Support
• Aufgaben & Reflexion

––––––––––––––––––––

**PURCHASE PRICES:**
**299€** (Komplettpaket)
––––––––––––––––––––""",
        inline=False
    )
    
    embed.set_footer(text="Success Hub | Produkte", icon_url=bot.user.display_avatar.url)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="premiumupgrade", description="Zeigt Premium-Vorteile an")
async def premiumupgrade(interaction: discord.Interaction):
    """Zeigt Premium-Vorteile"""
    embed = discord.Embed(
        title="💎 **Premium Upgrade**",
        color=discord.Color.from_rgb(241, 196, 15),
        description="""
**✨ EXKLUSIVE PREMIUM VORTEILE:**

**1. Zugang zu exklusiven Channels**
• Private Business-Strategie-Chats
• VIP-Lounge mit Top-Entrepreneuren

**2. Wöchentliche Masterclasses**
• Live-Coachings mit Experten
• Aufzeichnungen aller Sessions

**3. 1:1 Mentoring**
• Monatliches Coaching mit dem Team
• Individuelle Business-Strategie

**4. Premium-Ressourcen**
• Templates, Checklisten & Tools
• Früher Zugang zu neuen Produkten

**5. Netzwerk-Events**
• Exklusive Meetups
• Business-Partner-Vermittlung

━━━━━━━━━━━━━━━━━━━━

**💶 PREIS:**
• Monatlich: 29,99€
• Jährlich: 299,99€ (2 Monate gratis)

➡️ **/ticket** für Premium-Upgrade erstellen!
        """
    )
    
    embed.set_footer(text="Success Hub | Premium", icon_url=bot.user.display_avatar.url)
    await interaction.response.send_message(embed=embed)

# ==================== ADMIN COMMANDS ====================

@bot.tree.command(name="ticket_setup", description="Sendet das Ticket-Menü in den aktuellen Channel (nur Admin)")
@app_commands.default_permissions(administrator=True)
async def ticket_setup(interaction: discord.Interaction):
    """Sendet das Ticket-Menü in den aktuellen Channel"""
    embed = discord.Embed(
        title="🎫 **Ticket System**",
        description="""
Wähle einen Ticket-Typ aus, um Support zu erhalten:

━━━━━━━━━━━━━━━━━━━━
**🆘 Support Ticket**
• Allgemeine Fragen
• Technische Probleme
• Hilfe & Support

**💰 Buy Ticket**
• Produktkauf
• Preisinformationen
• Zahlungsfragen

**⭐ Customer Ticket**
• Hilfe mit gekauften Produkten
• Zugangsprobleme
• Feedback zu Produkten
━━━━━━━━━━━━━━━━━━━━

⚠️ **Wichtig:** Troll-Tickets führen zu einem sofortigen Ban!
        """,
        color=discord.Color.from_rgb(52, 152, 219),
        timestamp=datetime.now()
    )
    
    if interaction.guild.icon:
        embed.set_thumbnail(url=interaction.guild.icon.url)
    
    if config.get('banner_url'):
        embed.set_image(url=config['banner_url'])
    
    embed.set_footer(text="Success Hub Support", icon_url=bot.user.display_avatar.url)
    
    view = TicketTypeView()
    
    await interaction.response.send_message(embed=embed, view=view)
    logger.info(f"Ticket-Menü wurde von {interaction.user.name} in {interaction.channel.name} gesendet")

# ==================== ERROR HANDLING ====================

@bot.event
async def on_command_error(ctx, error):
    """Globale Fehlerbehandlung"""
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ Du hast keine Berechtigung für diesen Befehl!")
    elif isinstance(error, commands.BotMissingPermissions):
        await ctx.send("❌ Der Bot hat nicht genügend Berechtigungen!")
    else:
        logger.error(f"Command Error: {error}")

@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    """Fehlerbehandlung für Slash Commands"""
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ Du hast keine Berechtigung für diesen Befehl!", ephemeral=True)
    else:
        logger.error(f"Slash Command Error: {error}")
        await interaction.response.send_message("❌ Ein Fehler ist aufgetreten!", ephemeral=True)

# ==================== BOT START ====================

if __name__ == "__main__":
    try:
        bot.run(config['token'])
    except Exception as e:
        logger.error(f"Bot konnte nicht starten: {e}")