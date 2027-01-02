	.section .rodata.strecke,"",@
	.globl datei_strecke
	.p2align 4
datei_strecke:
	.incbin "run/n700s_route.bin"
	.globl datei_strecke_ende
datei_strecke_ende:
	.int8 0
	.size datei_strecke, .-datei_strecke
	.size datei_strecke_ende, 1
	.section .rodata.bahnhof,"",@
	.globl datei_bahnhof
datei_bahnhof:
	.incbin "run/n700s_bahnhof.txt"
	.globl datei_bahnhof_ende
datei_bahnhof_ende:
	.int8 0
	.size datei_bahnhof, .-datei_bahnhof
	.size datei_bahnhof_ende, 1
	.section .rodata.gleise,"",@
	.globl datei_gleise
	.p2align 2
datei_gleise:
	.incbin "run/n700s_gleise.bin"
	.globl datei_gleise_ende
datei_gleise_ende:
	.int8 0
	.size datei_gleise, .-datei_gleise
	.size datei_gleise_ende, 1
	.section .rodata.fahrplan,"",@
	.globl datei_fahrplan
	.p2align 2
datei_fahrplan:
	.incbin "run/n700s_fahrplan.txt"
	.globl datei_fahrplan_ende
datei_fahrplan_ende:
	.int8 0
	.size datei_fahrplan, .-datei_fahrplan
	.size datei_fahrplan_ende, 1
