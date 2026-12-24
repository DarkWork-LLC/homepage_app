from django.contrib import admin
from .models import Player, Room, NPC, Item, InventoryItem, ChatMessage, Party

admin.site.register(Player)
admin.site.register(Room)
admin.site.register(NPC)
admin.site.register(Item)
admin.site.register(InventoryItem)
admin.site.register(ChatMessage)
admin.site.register(Party)