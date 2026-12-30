#ifndef CFW_ARCHETYPE_RECORD_H
#define CFW_ARCHETYPE_RECORD_H

// Internal to the rebuilt ObjectList and its checked raw-data consumers.
// Share the owner's definitions so Mission can check a record without a new
// virtual slot, a second database scan, or caching pointers across reloads.
#include "ObjList.h"
#include <TSmartPointer.h>
#include <stddef.h>

struct BASIC_DATA;

struct ARCHDATATYPE
{
	C8 name[32];
	BASIC_DATA * objData;
	U32 dataSize;		// size of data chunk in bytes
	bool editDropable:1;	// if true, add to insertionlist
};

struct ARCHNODE
{
	struct ARCHNODE * prev, * next;
	U32 usage;
	ARCHDATATYPE * archDataType;
	COMPTR<IObjectFactory> factory;
	HANDLE hArchetype;

#ifndef FINAL_RELEASE

	struct NAMENODE
	{
		NAMENODE * pNext;
		const char * szName;
	} * nameList;

	~ARCHNODE (void)
	{
		reset();
	}

	void reset (void)		// flush the names list
	{
		NAMENODE * node = nameList;

		while (node)
		{
			nameList = node->pNext;
			delete node;
			node = nameList;
		}
	}

	void addName (const char * name)
	{
		if (name)
		{
			NAMENODE * node = new NAMENODE;
			node->pNext = nameList;
			nameList = node;
			node->szName = name;
		}
	}

	void removeName (const char * name)
	{
		if (name)
		{
			NAMENODE * node = nameList, *prev=0;

			while (node)
			{
	//			if (strcmp(name, node->szName) == 0)
				if (name == node->szName)
				{
					if (prev)
						prev->pNext = node->pNext;
					else
						nameList = node->pNext;
					delete node;
					break;
				}

				prev = node;
				node = node->pNext;
			}
		}
	}

#endif

	ARCHNODE (void)
	{
		memset(this, 0, sizeof(*this));
	}

private:
	// not allowed
	ARCHNODE & operator = (const ARCHNODE & obj)
	{
		return *this;
	}
};

static_assert(offsetof(ARCHNODE, archDataType) == 12, "Win32 archetype descriptor");
static_assert(offsetof(ARCHDATATYPE, objData) == 32, "Win32 raw data");
static_assert(offsetof(ARCHDATATYPE, dataSize) == 36, "Win32 record size");

inline U32 GetArchetypeRecordSize (PARCHETYPE archetype, const void * data)
{
	if (!archetype || !archetype->archDataType || !data || archetype->archDataType->objData != data)
		return 0;
	return archetype->archDataType->dataSize;
}

#endif
