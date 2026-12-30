#ifndef CFW_RETAIL_FLAGSHIP_H
#define CFW_RETAIL_FLAGSHIP_H

#include "ArchetypeRecord.h"
#include <DFlagship.h>
#include <string.h>

// The disk prefix is shared. Retail has a distinct 100-byte tail after it.
struct RetailFlagshipTail
{
	SINGLE attackRadius;
	U32 admiralHotkey;
	struct Modifiers
	{
		SINGLE damage, shields, supplyUsage, rangeModifier, speed, sensors;
	} general, special;
	U32 bonusShips[5];
	U8 antiSolarian, antiTerran, antiMantis, superFighters, platformKiller, evasiveManuvers;
	U8 padding[2];
	BT_FLAGSHIP_DATA::_toolbarInfo toolbarInfo;

	const Modifiers & forShip (M_OBJCLASS shipClass) const
	{
		// Retail checks all five slots, including entries equal to zero.
		for (U32 i = 0; i < 5; ++i)
			if (bonusShips[i] == static_cast<U32>(shipClass))
				return special;
		return general;
	}
};

static const U32 RETAIL_FLAGSHIP_BYTES = sizeof(BASE_SPACESHIP_DATA) + sizeof(RetailFlagshipTail);
static_assert(sizeof(BASE_SPACESHIP_DATA) == 644, "retail spaceship prefix");
static_assert(RETAIL_FLAGSHIP_BYTES == 744, "retail flagship record");
static_assert(offsetof(RetailFlagshipTail, admiralHotkey) == 4, "retail hotkey at 648");
static_assert(sizeof(RetailFlagshipTail::Modifiers) == 24, "six retail modifiers");
static_assert(offsetof(RetailFlagshipTail, general) == 8, "general modifiers at 652");
static_assert(offsetof(RetailFlagshipTail, special) == 32, "favored modifiers at 676");
static_assert(offsetof(RetailFlagshipTail, bonusShips) == 56, "ship classes at 700");
static_assert(offsetof(RetailFlagshipTail, antiSolarian) == 76, "ability flags at 720");
static_assert(offsetof(RetailFlagshipTail, evasiveManuvers) == 81, "evasive flag at 725");
static_assert(offsetof(RetailFlagshipTail, toolbarInfo) == 84, "retail toolbar at 728");
static_assert(sizeof(BT_FLAGSHIP_DATA::_toolbarInfo) == 16, "four toolbar values");

inline bool ReadRetailFlagshipTail (PARCHETYPE archetype, const void * data, RetailFlagshipTail & tail)
{
	if (GetArchetypeRecordSize(archetype, data) != RETAIL_FLAGSHIP_BYTES)
		return false;
	memcpy(&tail, static_cast<const U8 *>(data) + sizeof(BASE_SPACESHIP_DATA), sizeof(tail));
	return true;
}

#endif
